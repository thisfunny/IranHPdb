import hashlib,json,sqlite3,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Scripts'))
from iranhpdb import iran,clean,eligible_run,fasta_metrics,schema,sqlvalue,choose_preferred,curate,read_json
import discovery

@pytest.mark.parametrize('value',['Iran','IRN','Iran: Tehran','Islamic Republic of Iran','Iran (Islamic Republic of)'])
def test_country_variants(value):assert iran(value)

@pytest.mark.parametrize('value',['Iranian laboratory','University of Tehran, Iran','Australia: Perth',None,'Iraq'])
def test_false_positive_country(value):assert not iran(value)

@pytest.mark.parametrize('value',[None,'','missing','not collected','not provided','NA'])
def test_missing(value):assert clean(value) is None

def test_wgs_requires_strategy_and_source():
    assert eligible_run('WGS','GENOMIC')
    assert not eligible_run('AMPLICON','GENOMIC')
    assert not eligible_run('WGS','METAGENOMIC')

def test_fasta_metrics_and_multiplicity():
    data=b'>a\nACGTNN\n>b\nGG\n'
    m=fasta_metrics(data)
    assert m['Sequence_Length_bp']==8 and m['Sequence_Record_Count']==2 and m['Sequence_N50']==6
    assert m['GC_Percent_ACGT']==pytest.approx(100*4/6)
    assert m['SHA256']==hashlib.sha256(data).hexdigest()
    assert fasta_metrics(b'>b\nGG\n>a\nACGTNN\n')['Canonical_Sequence_SHA256']==m['Canonical_Sequence_SHA256']
    assert fasta_metrics(b'>a\nGG\n>b\nGG\n')['Canonical_Sequence_SHA256']!=fasta_metrics(b'>a\nGG\n')['Canonical_Sequence_SHA256']

@pytest.mark.parametrize('data',[b'',b'<html>Error</html>',b'>a\n>b\nACGT',b'>a\nXYZ',b'>a\n'])
def test_invalid_fasta(data):
    with pytest.raises(ValueError):fasta_metrics(data)

def test_sql_serialization():
    text="O'Brien\\file\nUnicode \u0627"
    value=sqlvalue(text)
    encoded=value.split("'")[1]
    assert bytes.fromhex(encoded).decode('utf8')==text
    assert sqlvalue(None)=='NULL' and sqlvalue(4)=='4'

def test_no_join_multiplication_and_constraints():
    c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript(schema())
    c.execute("INSERT INTO Strains(Strain_ID,BioSample_ID) VALUES ('I1','S1')")
    for i in range(2):c.execute('INSERT INTO Sequencing(Sequencing_ID,Strain_ID,SRA_Accession) VALUES (?,?,?)',(str(i),'I1','SRR'+str(i)))
    for i in range(3):
        c.execute('INSERT INTO `References`(Reference_ID) VALUES (?)',(str(i),))
        c.execute('INSERT INTO Strain_References(Strain_ID,Reference_ID) VALUES (?,?)',('I1',str(i)))
    row=c.execute('SELECT Run_Count,Reference_Count FROM Master_Inventory').fetchall()
    assert row==[(2,3)]
    with pytest.raises(sqlite3.IntegrityError):c.execute("INSERT INTO Sequencing(Sequencing_ID,Strain_ID) VALUES ('bad','unknown')")
    with pytest.raises(sqlite3.IntegrityError):c.execute("INSERT INTO Strains(Strain_ID,BioSample_ID) VALUES ('I2','S1')")

def test_sample_identity_pairing_idempotence_and_distinct_identical_sequences(tmp_path):
    work=tmp_path/'work';work.mkdir()
    reports=[]
    for i in range(2):
        acc='GCA_00000000'+str(i+1)+'.1'
        reports.append(dict(accession=acc,paired_accession=acc.replace('GCA','GCF'),organism={'tax_id':210,'organism_name':'Helicobacter pylori'},assembly_info={'assembly_status':'current','assembly_level':'Contig','biosample':{'accession':'S'+str(i),'geo_loc_name':'Iran','strain':'same-name'}},assembly_stats={'total_sequence_length':'4','number_of_contigs':1,'contig_n50':4}))
    ref=dict(reports[0]);ref['accession']=reports[0]['paired_accession'];ref['paired_accession']=reports[0]['accession'];reports.append(ref)
    (work/'datasets_all.json').write_text(json.dumps(reports))
    first=curate(tmp_path);second=curate(tmp_path)
    assert len(first['Strains'])==2 and len(first['Genomes'])==2
    assert [s['Strain_ID'] for s in first['Strains']]==[s['Strain_ID'] for s in second['Strains']]
    assert first==second

def test_cache_resume_and_retry(tmp_path,monkeypatch):
    monkeypatch.setattr(discovery,'WORK',tmp_path);monkeypatch.setattr(discovery,'CACHE',tmp_path)
    monkeypatch.setattr(discovery.time,'sleep',lambda _:None)
    class Response:
        status_code=200;content=b'public evidence';headers={}
        def raise_for_status(self):pass
    calls=[]
    def get(*a,**k):
        calls.append(1)
        if len(calls)==1:raise discovery.requests.ConnectionError('temporary network failure')
        return Response()
    monkeypatch.setattr(discovery.SESSION,'get',get)
    assert discovery.get('https://example.org/public')==b'public evidence'
    assert discovery.get('https://example.org/public')==b'public evidence'
    assert len(calls)==2

def test_preferred_downloaded_before_unavailable():
    t={'Strains':[{'Strain_ID':'I'}],'Genomes':[dict(Strain_ID='I',Genome_ID='A',Download_Status='pending',Assembly_Level='Complete Genome',Contig_Count=1,N50=100),dict(Strain_ID='I',Genome_ID='B',Download_Status='downloaded',Assembly_Level='Contig',Contig_Count=20,N50=10)]}
    choose_preferred(t)
    assert [g['Is_Preferred'] for g in t['Genomes']]==[0,1]

def test_supplement_all_sheets_and_row_locators(tmp_path):
    import openpyxl
    from reconcile import sheets
    w=openpyxl.Workbook();a=w.active;a.title='New';a.append(['Title']);a.append(['Strain','BioSample']);a.append(['A','S1'])
    b=w.create_sheet('Public');b.append(['Title']);b.append(['Strain','BioSample']);b.append(['B','S2'])
    p=tmp_path/'supplement.xlsx';w.save(p)
    assert list(sheets(p,2))==[('New',3,{'Strain':'A','BioSample':'S1'}),('Public',3,{'Strain':'B','BioSample':'S2'})]

def test_ena_multiple_runs_one_sample(tmp_path):
    work=tmp_path/'work';work.mkdir()
    rows=[dict(sample_accession='SAMN1',run_accession='SRR'+str(i),library_strategy='WGS',library_source='GENOMIC',country='Iran',strain='one',tax_id='210',study_accession='PRJNA1',experiment_accession='SRX1') for i in range(2)]
    (work/'ena_read_run.json').write_text(json.dumps(rows))
    result=curate(tmp_path)
    assert len(result['Strains'])==1 and len(result['Sequencing'])==2
    assert result['Strains'][0]['Genome_Availability']=='raw_reads_only'

def test_country_conflict_withholds_sample(tmp_path):
    work=tmp_path/'work';work.mkdir()
    rows=[dict(sample_accession='SAMN1',run_accession='SRR1',library_strategy='WGS',library_source='GENOMIC',country='Iran',strain='one',tax_id='210')]
    (work/'ena_sample.json').write_text(json.dumps([dict(sample_accession='SAMN1',country='Australia: Perth',strain='one')]))
    (work/'ena_read_run.json').write_text(json.dumps(rows))
    result=curate(tmp_path)
    assert not result['Strains']
    assert 'conflicting collection country' in (tmp_path/'QC/candidate_review.csv').read_text()
