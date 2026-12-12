"""IranHpDB: evidence-based local genome catalogue and portable exports."""
import argparse, collections, csv, hashlib, io, json, re, shutil, sqlite3, sys, zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
import discovery as net

ROOT=Path(__file__).resolve().parents[1]
CLOSED_COHORT_SAMPLES={'SAMN39323498','SAMN39330793','SAMN39335246','SAMN39335247'}
TABLES={
 'Strains':'Strain_ID Original_Strain_Name BioSample_ID Country Province City Collection_Year Isolation_Source Disease Genome_Availability Origin_Evidence'.split(),
 'Genomes':'Genome_ID Strain_ID BioProject_ID GenBank_Accession RefSeq_Accession WGS_Accession Assembly_Level Genome_Length_bp GC_Content Contig_Count N50 Genome_File Download_URL Release_Date Is_Preferred Download_Status SHA256 Source_Repository'.split(),
 'Sequencing':'Sequencing_ID Strain_ID BioProject_ID SRA_Accession Experiment_Accession Sequencing_Platform Library_Layout Library_Strategy Download_URL'.split(),
 'References':'Reference_ID Title Authors Publication_Year Journal DOI PMID BioProject_ID URL Source_Type'.split(),
 'Strain_References':'Strain_ID Reference_ID Evidence_Locator Evidence_Note'.split()}
MISSING={'','missing','not collected','not provided','not applicable','unknown','na','n/a','none','null','not available','restricted access'}

def clean(value):
    if value is None:return None
    v=str(value).strip()
    return None if v.lower() in MISSING else v

def iran(value):
    v=(clean(value) or '').split(':')[0].strip().casefold()
    return v in {'iran','irn','islamic republic of iran','iran (islamic republic of)'}

def eligible_run(strategy,source):return strategy=='WGS' and source=='GENOMIC'

def read_json(path,default=None):
    if not path.exists() and path.parent.name=='work' and path.name in ('canonical.json','stable_ids.json'):
        path=path.parent.parent/'Metadata'/path.name
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else default

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.part')
    temp.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8');temp.replace(path)

def csvout(path,rows,fields=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    fields=fields or list(dict.fromkeys(k for row in rows for k in row)) or ['status','reason']
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

def attrs(b):
    d={x.get('name'):x.get('value') for x in b.get('attributes',[])}
    for k in ('geo_loc_name','strain','collection_date','isolation_source','host_disease'):d.setdefault(k,b.get(k))
    return d

def fasta_metrics(data):
    text=data.decode('ascii');seqs=[];parts=[];headers=[]
    for line in text.splitlines():
        line=line.strip()
        if not line:continue
        if line.startswith('>'):
            if headers:
                if not parts:raise ValueError('Empty sequence')
                seqs.append(''.join(parts));parts=[]
            if len(line)==1:raise ValueError('Empty FASTA header')
            headers.append(line[1:])
        else:
            if not headers:raise ValueError('Not a FASTA file')
            s=''.join(line.split()).upper()
            if set(s)-set('ACGTRYSWKMBDHVN'):raise ValueError('Invalid nucleotide symbol')
            parts.append(s)
    if not headers or not parts:raise ValueError('Missing/empty sequences')
    seqs.append(''.join(parts));lengths=sorted(map(len,seqs),reverse=True);total=sum(lengths)
    cumulative=0
    for n in lengths:
        cumulative+=n
        if cumulative>=total/2:n50=n;break
    acgt=sum(sum(s.count(c) for c in 'ACGT') for s in seqs)
    gc=sum(s.count('G')+s.count('C') for s in seqs)
    canon=hashlib.sha256('\n'.join(sorted(seqs)).encode()).hexdigest()
    return dict(SHA256=hashlib.sha256(data).hexdigest(),File_Bytes=len(data),Sequence_Length_bp=total,Sequence_Record_Count=len(seqs),Sequence_N50=n50,GC_Percent_ACGT=100*gc/acgt if acgt else None,Canonical_Sequence_SHA256=canon)

def curate(root):
    work=root/'work';samples={}; evidence=[];conflicts=[];review=[];excluded=[];aliases=[]
    def add_sample(acc,a,source,taxon=None,name=None):
        if not acc:return
        s=samples.setdefault(acc,dict(attrs={},sources=[],taxon=taxon,name=name))
        s['sources'].append(source)
        for k,v in a.items():
            v=clean(v)
            if v is None:continue
            old=s['attrs'].get(k)
            if old and old!=v:
                conflicts.append(dict(BioSample=acc,Field=k,Value_1=old,Value_2=v,Source=source,Resolution='retain first value; country conflicts require review'))
                if k=='geo_loc_name' and iran(old)!=iran(v):s['country_conflict']=True
            else:s['attrs'][k]=v
        s['name']=s['name'] or name
    for f in sorted(work.glob('biosample_*.xml'))+list(work.glob('own_biosamples.xml')):
        for b in ET.parse(f).getroot().iter('BioSample'):
            a={x.get('harmonized_name') or x.get('attribute_name'):x.text for x in b.findall('./Attributes/Attribute')}
            org=b.find('./Description/Organism')
            add_sample(b.get('accession'),a,'https://www.ncbi.nlm.nih.gov/biosample/'+b.get('accession'),org.get('taxonomy_id') if org is not None else None,a.get('strain'))
    reports=read_json(work/'datasets_all.json',[])
    for r in reports:
        b=r.get('assembly_info',{}).get('biosample',{})
        add_sample(b.get('accession'),attrs(b),'https://www.ncbi.nlm.nih.gov/datasets/genome/'+r['accession']+'/',r.get('organism',{}).get('tax_id'),r.get('organism',{}).get('infraspecific_names',{}).get('strain'))
    for b in read_json(work/'ena_sample.json',[]):
        acc=b['sample_accession'];a={'geo_loc_name':b.get('country'),'strain':b.get('strain'),'collection_date':b.get('collection_date')}
        add_sample(acc,a,'https://www.ebi.ac.uk/ena/browser/view/'+acc,b.get('tax_id'),b.get('strain'))
        for alt in b.get('secondary_sample_accession','').split(';'):
            if alt:aliases.append(dict(BioSample_ID=acc,Alias=alt,Source='ENA sample API'))
    for b in read_json(work/'supplement_mapping.json',[]):
        if b.get('BioSample'):
            add_sample(b['BioSample'],{'geo_loc_name':'Iran','strain':b.get('Strain name')},b['Source_URL']+' '+b['Locator'],'210',b.get('Strain name'))
    runs={}
    for f in work.glob('sra_*.xml'):
        for p in ET.parse(f).getroot().iter('EXPERIMENT_PACKAGE'):
            e=p.find('EXPERIMENT');b=p.find('SAMPLE')
            if e is None or b is None:continue
            acc=b.findtext('./IDENTIFIERS/EXTERNAL_ID[@namespace="BioSample"]')
            a={x.findtext('TAG'):x.findtext('VALUE') for x in b.findall('./SAMPLE_ATTRIBUTES/SAMPLE_ATTRIBUTE')}
            add_sample(acc,a,'https://www.ncbi.nlm.nih.gov/sra/'+e.get('accession'),b.findtext('./SAMPLE_NAME/TAXON_ID'),a.get('strain'))
            strategy=e.findtext('.//LIBRARY_STRATEGY');source=e.findtext('.//LIBRARY_SOURCE')
            for run in p.findall('./RUN_SET/RUN'):
                if not eligible_run(strategy,source) or run.get('is_public')!='true':
                    excluded.append(dict(Accession=run.get('accession'),Reason='not public genomic WGS'));continue
                platform=e.find('PLATFORM');layout=e.find('.//LIBRARY_LAYOUT')
                runs[run.get('accession')]=dict(sample=acc,project=e.findtext('.//STUDY_REF/IDENTIFIERS/EXTERNAL_ID[@namespace="BioProject"]'),experiment=e.get('accession'),platform=platform[0].tag if platform is not None and len(platform) else None,layout=layout[0].tag if layout is not None and len(layout) else None)
    for b in read_json(work/'ena_read_run.json',[]):
        if not eligible_run(b.get('library_strategy'),b.get('library_source')):continue
        acc=b['sample_accession'];run=b['run_accession']
        add_sample(acc,{'geo_loc_name':b.get('country'),'strain':b.get('strain')},'https://www.ebi.ac.uk/ena/browser/view/'+run,b.get('tax_id'),b.get('strain'))
        runs.setdefault(run,dict(sample=acc,project=b.get('study_accession'),experiment=b.get('experiment_accession'),platform=b.get('instrument_platform'),layout=b.get('library_layout')))
    assemblies={}
    for r in reports:
        info=r.get('assembly_info',{});b=info.get('biosample',{});acc=r['accession'];sample=b.get('accession')
        if not sample:continue
        if info.get('assembly_status')!='current':continue
        if r.get('organism',{}).get('organism_name','').startswith('Helicobacter pylori') is False:continue
        pair=r.get('paired_accession');key=acc if acc.startswith('GCA_') else pair or acc
        if key not in assemblies or acc.startswith('GCA_'):assemblies[key]=(sample,r)
    assembly_samples={s for s,r in assemblies.values()};run_samples={r['sample'] for r in runs.values()}
    ids=read_json(work/'stable_ids.json',{})
    confirmed=[]
    for acc,s in sorted(samples.items()):
        a=s['attrs']
        if s.get('country_conflict'):
            review.append(dict(BioSample=acc,Name=s['name'],Reason='conflicting collection country'));continue
        if not iran(a.get('geo_loc_name')):continue
        if acc not in assembly_samples and acc not in run_samples:
            review.append(dict(BioSample=acc,Name=s['name'],Reason='Iranian BioSample; no verified public assembly or genomic WGS run yet'));continue
        if acc not in ids:ids[acc]=f'IRHP{max([int(v[4:]) for v in ids.values()] or [0])+1:06d}'
        confirmed.append(acc)
    write_json(work/'stable_ids.json',ids)
    tables={k:[] for k in TABLES};usedrefs={};rels=set()
    def ref(strain,url,title,locator,note):
        if url not in usedrefs:
            rid='REF'+hashlib.sha256(url.encode()).hexdigest()[:12];usedrefs[url]=rid
            tables['References'].append(dict(Reference_ID=rid,Title=title,URL=url,Source_Type='repository'))
        rid=usedrefs[url]
        if (strain,rid) not in rels:
            rels.add((strain,rid));tables['Strain_References'].append(dict(Strain_ID=strain,Reference_ID=rid,Evidence_Locator=locator,Evidence_Note=note))
    for acc in confirmed:
        s=samples[acc];a=s['attrs'];sid=ids[acc];year=re.match(r'^(\d{4})(?:$|[-/])',a.get('collection_date',''))
        row=dict(Strain_ID=sid,Original_Strain_Name=a.get('strain') or s['name'] or acc,BioSample_ID=acc,Country='Iran',Province=None,City=None,Collection_Year=int(year[1]) if year else None,Isolation_Source=a.get('isolation_source'),Disease=a.get('host_disease'),Genome_Availability='assembly_unavailable' if acc in assembly_samples else 'raw_reads_only',Origin_Evidence='BioSample:'+acc)
        tables['Strains'].append(row)
        url='https://www.ncbi.nlm.nih.gov/biosample/'+acc
        ref(sid,url,'BioSample '+acc,'geo_loc_name','Explicit sample collection country: '+a['geo_loc_name'])
        for field in ('geo_loc_name','collection_date','isolation_source','host_disease'):
            if a.get(field):evidence.append(dict(Strain_ID=sid,BioSample_ID=acc,Field=field,Original_Value=a[field],Source_URL=url))
    confirmed=set(confirmed)
    for key,(sample,r) in sorted(assemblies.items()):
        if sample not in confirmed:continue
        sid=ids[sample];info=r['assembly_info'];st=r.get('assembly_stats',{});acc=r['accession'];pair=r.get('paired_accession')
        row=dict(Genome_ID=key,Strain_ID=sid,BioProject_ID=info.get('bioproject_accession'),GenBank_Accession=acc if acc.startswith('GCA_') else pair,RefSeq_Accession=acc if acc.startswith('GCF_') else pair,WGS_Accession=r.get('wgs_info',{}).get('wgs_project_accession'),Assembly_Level=info.get('assembly_level'),Genome_Length_bp=int(st['total_sequence_length']) if st.get('total_sequence_length') else None,GC_Content=st.get('gc_percent'),Contig_Count=st.get('number_of_contigs'),N50=st.get('contig_n50'),Genome_File=None,Download_URL='https://api.ncbi.nlm.nih.gov/datasets/v2/genome/accession/'+key+'/download?include_annotation_type=GENOME_FASTA',Release_Date=info.get('release_date'),Is_Preferred=0,Download_Status='pending',SHA256=None,Source_Repository='NCBI')
        tables['Genomes'].append(row)
        ref(sid,'https://www.ncbi.nlm.nih.gov/datasets/genome/'+acc+'/','NCBI assembly '+acc,acc,'Public current isolate genome assembly')
    for run,r in sorted(runs.items()):
        if r['sample'] not in confirmed:continue
        sid=ids[r['sample']];url='https://www.ncbi.nlm.nih.gov/sra/'+run
        tables['Sequencing'].append(dict(Sequencing_ID=run,Strain_ID=sid,BioProject_ID=r['project'],SRA_Accession=run,Experiment_Accession=r['experiment'],Sequencing_Platform=r['platform'],Library_Layout=r['layout'],Library_Strategy='WGS',Download_URL=url))
        ref(sid,url,'Public genomic WGS run '+run,run,'WGS strategy, GENOMIC source, public run')
    # Keep verified download state on a resumed curation.
    old=read_json(work/'canonical.json',{})
    oldg={g['Genome_ID']:g for g in old.get('Genomes',[])}
    for g in tables['Genomes']:
        o=oldg.get(g['Genome_ID'],{})
        if o.get('Download_Status')=='downloaded' and (root/o['Genome_File']).exists():
            for k in ('Genome_File','SHA256','Download_Status'):g[k]=o[k]
    choose_preferred(tables)
    write_json(work/'canonical.json',tables)
    csvout(root/'Sources/evidence.csv',evidence)
    closed=[dict(r,Reason='No public assembly; owner confirmed permanently unavailable; follow-up closed') for r in review if r['BioSample'] in CLOSED_COHORT_SAMPLES]
    review=[r for r in review if r['BioSample'] not in CLOSED_COHORT_SAMPLES]
    csvout(root/'QC/closed_cohort_records.csv',closed)
    csvout(root/'QC/candidate_review.csv',review)
    csvout(root/'QC/exclusions.csv',excluded)
    candidate_samples=confirmed|{r['BioSample'] for r in review}
    csvout(root/'QC/metadata_conflicts.csv',[r for r in conflicts if r['BioSample'] in candidate_samples])
    csvout(root/'Metadata/accession_aliases.csv',[dict(x,Strain_ID=ids.get(x['BioSample_ID'])) for x in aliases if x['BioSample_ID'] in confirmed])
    print('Curated', {k:len(v) for k,v in tables.items()},flush=True)
    return tables

def choose_preferred(tables):
    levels={'Complete Genome':0,'Chromosome':1,'Scaffold':2,'Contig':3}
    grouped=collections.defaultdict(list)
    for g in tables['Genomes']:g['Is_Preferred']=0;grouped[g['Strain_ID']].append(g)
    for s in tables['Strains']:
        gs=grouped[s['Strain_ID']]
        if not gs:continue
        gs.sort(key=lambda g:(g['Download_Status']!='downloaded',levels.get(g['Assembly_Level'],9),g['Contig_Count'] or 10**9,-(g['N50'] or 0),g['Genome_ID']))
        gs[0]['Is_Preferred']=1
        s['Genome_Availability']=('complete_assembly' if gs[0]['Assembly_Level']=='Complete Genome' else 'draft_assembly') if gs[0]['Download_Status']=='downloaded' else 'assembly_unavailable'

def download(root,limit=None,retry=False):
    tables=read_json(root/'work/canonical.json');folder=root/'Genomes';folder.mkdir(exist_ok=True)
    targets=[g for g in tables['Genomes'] if g['Download_Status']=='pending' or retry and g['Download_Status']!='downloaded']
    if limit:targets=targets[:limit]
    estimate=sum(g['Genome_Length_bp'] or 2_000_000 for g in targets)*4
    if shutil.disk_usage(root).free<estimate+500_000_000:raise RuntimeError('Insufficient disk space')
    metrics=read_json(root/'work/metrics.json',{})
    for i in range(0,len(targets),25):
        batch=targets[i:i+25];accessions=','.join(g['Genome_ID'] for g in batch)
        url='https://api.ncbi.nlm.nih.gov/datasets/v2/genome/accession/'+accessions+'/download'
        try:
            raw=net.get(url,{'include_annotation_type':'GENOME_FASTA'})
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                bad=z.testzip()
                if bad:raise ValueError('ZIP checksum failure: '+bad)
                catalog=json.loads(z.read('ncbi_dataset/data/dataset_catalog.json'))
                records={a['accession']:a for a in catalog.get('assemblies',[]) if 'accession' in a}
                # Preserve authoritative package identity mapping outside release.
                write_json(root/'work'/('package_'+batch[0]['Genome_ID']+'.json'),catalog)
                for g in batch:
                    try:
                        rec=records[g['Genome_ID']]
                        paths=[f['filePath'] for f in rec.get('files',[]) if f.get('fileType')=='GENOMIC_NUCLEOTIDE_FASTA']
                        if len(paths)!=1:raise ValueError('Expected one genomic FASTA in manifest')
                        path='ncbi_dataset/data/'+paths[0]
                        data=z.read(path);m=fasta_metrics(data)
                        filename=f"Genomes/{g['Strain_ID']}__{g['Genome_ID']}.fna"
                        target=root/filename
                        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()!=m['SHA256']:raise ValueError('Existing file differs; will not overwrite')
                        target.write_bytes(data)
                        g.update(Genome_File=filename,Download_Status='downloaded',SHA256=m['SHA256'])
                        metrics[g['Genome_ID']]=dict(Genome_ID=g['Genome_ID'],**m,Repository_Length_bp=g['Genome_Length_bp'],Length_Difference=m['Sequence_Length_bp']-(g['Genome_Length_bp'] or m['Sequence_Length_bp']))
                        print('Verified',g['Genome_ID'],m['Sequence_Length_bp'],flush=True)
                    except Exception as e:
                        g['Download_Status']='download_failed';g['Download_Error']=str(e);print('FAILED',g['Genome_ID'],str(e),flush=True)
        except Exception as e:
            for g in batch:g['Download_Status']='download_failed';g['Download_Error']=str(e)
            print('Batch failure',str(e),flush=True)
        choose_preferred(tables);write_json(root/'work/canonical.json',tables);write_json(root/'work/metrics.json',metrics)
    csvout(root/'QC/genome_file_metrics.csv',list(metrics.values()))
    csvout(root/'QC/missing_FASTA_accessions.csv',[dict(Genome_ID=g['Genome_ID'],Status=g['Download_Status'],Reason=g.get('Download_Error','not attempted'),URL=g['Download_URL']) for g in tables['Genomes'] if g['Download_Status']!='downloaded'])

def schema(mysql=False):
    numeric={'Collection_Year','Genome_Length_bp','Contig_Count','N50','Is_Preferred','Publication_Year'}
    long={'Title','Authors','Evidence_Note','Evidence_Locator','Origin_Evidence','Download_URL','URL','Original_Strain_Name','Isolation_Source','Disease'}
    out=[]
    for table,fields in TABLES.items():
        defs=[]
        for f in fields:
            typ='INTEGER' if f in numeric else 'DECIMAL(8,4)' if f=='GC_Content' else 'TEXT' if not mysql or f in long else 'VARCHAR(255)'
            pk=table!='Strain_References' and f==fields[0]
            defs.append(f'`{f}` {typ}'+(' PRIMARY KEY' if pk else ''))
        if table=='Strain_References':defs+=['PRIMARY KEY (`Strain_ID`,`Reference_ID`)','FOREIGN KEY (`Reference_ID`) REFERENCES `References` (`Reference_ID`)']
        if table in ('Genomes','Sequencing','Strain_References'):defs.append('FOREIGN KEY (`Strain_ID`) REFERENCES `Strains` (`Strain_ID`)')
        for f in {'Strains':['BioSample_ID'],'Genomes':['GenBank_Accession','RefSeq_Accession'],'Sequencing':['SRA_Accession']}.get(table,[]):defs.append(f'UNIQUE (`{f}`)')
        if table=='Genomes':defs+=['CHECK (`Is_Preferred` IN (0,1))','CHECK (`GenBank_Accession` IS NOT NULL OR `RefSeq_Accession` IS NOT NULL OR `WGS_Accession` IS NOT NULL)']
        suffix=' ENGINE=InnoDB DEFAULT CHARSET=utf8mb4' if mysql else ''
        out.append('CREATE TABLE `'+table+'` (\n  '+',\n  '.join(defs)+'\n)'+suffix+';')
    for table,cols in {'Strains':['Country','Province','City','Collection_Year'],'Genomes':['Strain_ID','BioProject_ID'],'Sequencing':['Strain_ID','BioProject_ID'],'References':['DOI']}.items():
        for col in cols:out.append(f'CREATE INDEX `idx_{table}_{col}` ON `{table}` (`{col}`);')
    for col in ('Original_Strain_Name','Disease'):
        key=f'`{col}`(191)' if mysql else f'`{col}`'
        out.append(f'CREATE INDEX `idx_Strains_{col}` ON Strains ({key});')
    out+=['CREATE VIEW All_Assemblies AS SELECT * FROM Genomes;',
     'CREATE VIEW Master_Inventory AS SELECT s.*, g.GenBank_Accession, g.RefSeq_Accession, g.Assembly_Level, g.Genome_Length_bp, g.GC_Content, g.Contig_Count, g.N50, g.Genome_File, g.Download_Status, g.BioProject_ID, COALESCE(q.Run_Count,0) AS Run_Count, COALESCE(r.Reference_Count,0) AS Reference_Count FROM Strains s LEFT JOIN Genomes g ON s.Strain_ID=g.Strain_ID AND g.Is_Preferred=1 LEFT JOIN (SELECT Strain_ID,COUNT(*) AS Run_Count FROM Sequencing GROUP BY Strain_ID) q ON s.Strain_ID=q.Strain_ID LEFT JOIN (SELECT Strain_ID,COUNT(*) AS Reference_Count FROM Strain_References GROUP BY Strain_ID) r ON s.Strain_ID=r.Strain_ID;']
    return '\n\n'.join(out)

def sqlvalue(value):
    if value is None:return 'NULL'
    if isinstance(value,(int,float)):return str(value)
    # UTF-8 hex literals are independent of SQL backslash-escape mode.
    return "CONVERT(X'"+str(value).encode('utf-8').hex()+"' USING utf8mb4)"

def build(root):
    tables=read_json(root/'work/canonical.json');dbdir=root/'Database';dbdir.mkdir(exist_ok=True)
    tmp=dbdir/'IranHpDB.building.sqlite'
    if tmp.exists():tmp.unlink()
    con=sqlite3.connect(tmp);con.execute('PRAGMA foreign_keys=ON');con.executescript(schema())
    mysqlschema=schema(True);sql=['-- IranHpDB populated export. Import into a NEW empty database selected by the user.','SET NAMES utf8mb4;',mysqlschema,'START TRANSACTION;']
    for t,fields in TABLES.items():
        csvout(root/'Metadata'/f'{t}.csv',tables[t],fields)
        cols=','.join('`'+f+'`' for f in fields)
        for row in tables[t]:
            values=[row.get(f) for f in fields]
            con.execute(f'INSERT INTO `{t}` ({cols}) VALUES ({",".join("?" for _ in fields)})',values)
            sql.append(f'INSERT INTO `{t}` ({cols}) VALUES ({",".join(map(sqlvalue,values))});')
    con.commit();con.row_factory=sqlite3.Row
    inventory=[dict(r) for r in con.execute('SELECT * FROM Master_Inventory ORDER BY Strain_ID')]
    for r in inventory:r['Public_WGS_Runs']=';'.join(q['SRA_Accession'] for q in tables['Sequencing'] if q['Strain_ID']==r['Strain_ID'])
    refs={r['Reference_ID']:r for r in tables['References']}
    for r in inventory:r['DOIs']=';'.join(sorted({refs[q['Reference_ID']]['DOI'] for q in tables['Strain_References'] if q['Strain_ID']==r['Strain_ID'] and refs[q['Reference_ID']].get('DOI')}))
    csvout(root/'Metadata/Master_inventory.csv',inventory)
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not con.execute('PRAGMA foreign_key_check').fetchall()
    con.close();tmp.replace(dbdir/'IranHpDB.sqlite')
    sql.append('COMMIT;');(dbdir/'IranHpDB.sql').write_text('\n'.join(sql)+'\n',encoding='utf-8')
    (dbdir/'schema.sql').write_text(mysqlschema,encoding='utf-8')
    (root/'Metadata/assembly_accessions.txt').write_text('\n'.join(g['Genome_ID'] for g in tables['Genomes'])+'\n')
    print('Built populated SQLite, MySQL SQL and CSV exports',flush=True)

def validate(root):
    tables=read_json(root/'work/canonical.json');errors=[];counts={t:len(rows) for t,rows in tables.items()};verified=0;totalbytes=0
    con=sqlite3.connect(root/'Database/IranHpDB.sqlite')
    integrity=con.execute('PRAGMA integrity_check').fetchall();fk=con.execute('PRAGMA foreign_key_check').fetchall()
    for t,fields in TABLES.items():
        rows=list(csv.DictReader((root/'Metadata'/f'{t}.csv').open(encoding='utf-8',newline='')))
        dbrows=con.execute(f'SELECT {",".join("`"+f+"`" for f in fields)} FROM `{t}`').fetchall()
        if len(rows)!=counts[t] or len(dbrows)!=counts[t]:errors.append(t+' count mismatch')
        normalized=lambda v:'' if v is None else str(v)
        if [[r[f] for f in fields] for r in rows]!=[[normalized(v) for v in r] for r in dbrows]:errors.append(t+' CSV/SQLite value mismatch')
    n=con.execute('SELECT COUNT(*) FROM Master_Inventory').fetchone()[0]
    if n!=counts['Strains']:errors.append('Inventory row multiplication')
    for g in tables['Genomes']:
        if g['Download_Status']=='downloaded':
            try:
                path=root/g['Genome_File'];m=fasta_metrics(path.read_bytes())
                if m['SHA256']!=g['SHA256']:errors.append('Checksum '+g['Genome_ID'])
                verified+=1;totalbytes+=path.stat().st_size
            except Exception as e:errors.append(g['Genome_ID']+': '+str(e))
    badpref=con.execute('SELECT Strain_ID FROM Genomes GROUP BY Strain_ID HAVING SUM(Is_Preferred)<>1').fetchall()
    if badpref:errors.append('Preferred assembly invariant')
    if integrity!=[('ok',)] or fk:errors.append('SQLite integrity')
    con.close()
    ownpath=root/'QC/own_30_genomes_reconciliation.csv'
    own=list(csv.DictReader(ownpath.open(encoding='utf8'))) if ownpath.exists() else []
    if not counts['Strains'] or not verified:errors.append('No populated genome release')
    live=read_json(root/'QC/live_mysql_validation.json',{})
    live_matches=(live.get('status')=='passed' and live.get('production_status')=='created_and_validated'
        and live.get('sql_sha256')==hashlib.sha256((root/'Database/IranHpDB.sql').read_text(encoding='utf8').encode('utf8')).hexdigest()
        and live.get('sqlite_sha256')==hashlib.sha256((root/'Database/IranHpDB.sqlite').read_bytes()).hexdigest())
    report=dict(retrieved_utc=datetime.now(timezone.utc).isoformat(),release_status='provisional',counts=counts,verified_FASTAs=verified,eligible_assemblies=counts['Genomes'],genome_bytes=totalbytes,isolates_with_FASTA=len({g['Strain_ID'] for g in tables['Genomes'] if g['Download_Status']=='downloaded'}),sqlite_integrity=integrity,foreign_key_errors=fk,errors=errors,live_mysql_tested=live_matches,own_30_status=dict(published_identities=len(own),verified_FASTAs=sum(x['FASTA_Availability']=='verified' for x in own),public_names_only=True,unavailable_assemblies_followup='closed_by_owner',legacy_aliases_scope='excluded_by_owner'),source_coverage_complete=False)
    write_json(root/'QC/validation_report.json',report);print(json.dumps(report,indent=2),flush=True)
    if errors:raise RuntimeError('Validation failed')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['discover','curate','download','build','validate','all','update','package']);p.add_argument('--workspace',type=Path,default=ROOT);p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--retry-unresolved',action='store_true');p.add_argument('--limit',type=int)
    args=p.parse_args();root=args.workspace.resolve()
    if args.dry_run:print('Would execute',args.action,'in',root,'; no files changed or downloads performed');return
    net.ROOT=root;net.WORK=root/'work';net.CACHE=net.WORK/'cache';net.CACHE.mkdir(parents=True,exist_ok=True)
    baseline=read_json(root/'work/canonical.json',{})
    if args.action=='update':
        if args.offline:raise ValueError('update requires network discovery')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        write_json(root/'work/history'/stamp/'canonical.json',baseline)
        # Fresh metadata namespace avoids reusing a previous release search snapshot.
        net.CACHE=root/'work/cache'/stamp;net.CACHE.mkdir(parents=True,exist_ok=True)
    actions=['discover','curate','download','build','validate','package'] if args.action in ('all','update') else [args.action]
    import reconcile
    reconcile.ROOT=root
    for action in actions:
        if action in ('discover','download') and args.offline:
            if args.action=='all':continue
            raise ValueError('Network action unavailable in --offline mode')
        if action=='discover':
            for task in (net.datasets,net.entrez,net.ena,net.literature,net.supplements,net.additional,net.followups,net.final_sources):
                try:task()
                except Exception as e:write_json(root/'work'/(task.__name__+'_error.json'),dict(error=str(e)));print(task.__name__,'incomplete:',e)
        elif action=='curate':
            if args.offline and not (root/'work/datasets_all.json').exists():
                if not baseline:raise ValueError('No local canonical snapshot to rebuild')
                write_json(root/'work/canonical.json',baseline)
            else:
                if (root/'work/supplements/12866_2026_5688_MOESM2_ESM.docx').exists():reconcile.prepare()
                curate(root)
        elif action=='download':download(root,args.limit,args.retry_unresolved)
        elif action=='build':
            if (root/'work/own_cohort.json').exists():reconcile.report()
            build(root)
        elif action=='validate':validate(root)
        elif action=='package':
            import release
            if args.offline and not (root/'work/http_log.jsonl').exists():
                print('Existing offline release validated; discovery audit cache is required to create a new release')
            else:release.package(root)
    if args.action=='update':
        current=read_json(root/'work/canonical.json');oldids={s['Strain_ID'] for s in baseline.get('Strains',[])};newids={s['Strain_ID'] for s in current['Strains']}
        write_json(root/'work/update_changes.json',dict(added=sorted(newids-oldids),no_longer_confirmed=sorted(oldids-newids),retained=len(oldids&newids)))

if __name__=='__main__':main()
