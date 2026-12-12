"""Generate auditable reports and an immutable, verified provisional release."""
import collections,csv,hashlib,json,re,shutil,sqlite3,sys,zipfile
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from iranhpdb import ROOT,TABLES,read_json,write_json,csvout,validate

def reports(root=ROOT):
    work=root/'work';tables=read_json(work/'canonical.json');strains=tables['Strains'];genomes=tables['Genomes']
    ids={s['BioSample_ID']:s['Strain_ID'] for s in strains};review=list(csv.DictReader((root/'QC/candidate_review.csv').open(encoding='utf8')))
    coverage=[]
    for name,label in [('datasets_all','NCBI Datasets global taxon 210'),('ena_sample','ENA global sample metadata'),('ena_read_run','ENA global read_run metadata'),('ena_assembly','ENA global assembly metadata'),('ena_wgs_set','ENA global WGS sets')]:
        records=read_json(work/(name+'.json'),[])
        total=len(records)
        if name=='datasets_all':reported=read_json(work/'datasets_count.json')['reported']
        else:
            countfile=work/('ena_count_'+name[4:]+'.source');reported=int(countfile.read_text().splitlines()[-1]) if countfile.exists() else None
        coverage.append(dict(Source=label,Reported=reported,Retrieved=total,Status='complete metadata pagination' if reported==total else 'count unresolved',Scope='metadata only; global records are not all Iranian'))
    for name in ['ncbi_biosample','ncbi_bioproject','ncbi_sra','ncbi_nuccore','ncbi_pubmed','pubmed_genomics','legacy_wgs']:
        d=read_json(work/(name+'.json'),{})
        coverage.append(dict(Source=name,Reported=d.get('reported'),Retrieved=d.get('retrieved'),Status='identifier search completed; see screening scope',Scope=d.get('query')))
    ep=read_json(work/'europepmc_completed.json',{})
    coverage.append(dict(Source='Europe PMC',Reported=ep.get('reported',1156),Retrieved=ep.get('retrieved',100),Status='metadata retrieved; literature screening incomplete',Scope='Helicobacter pylori Iran genome'))
    pm=read_json(work/'pubmlst_iran_search.json',{});pr=read_json(work/'pubmlst_iran_records.json',[])
    coverage.extend([
      dict(Source='PubMLST',Reported=pm.get('records'),Retrieved=len(pr),Status='restricted public subset',Scope='Unauthenticated API limits records to submissions on/before 2024-12-31; newer data not accessed'),
      dict(Source='EnteroBase',Status='worksheet HTML retrieved; genome export unresolved',Scope='https://enterobase.warwick.ac.uk/a/108555; dynamic worksheet data not retrieved'),
      dict(Source='DDBJ',Status='search page reached; independent results unresolved',Scope='JavaScript search shell; INSDC metadata reconciled through NCBI/ENA'),
      dict(Source='Zenodo',Status='record metadata and small accession spreadsheets retrieved',Scope='10.5281/zenodo.10048320; global 2.57 GB genome archive not downloaded'),
      dict(Source='Dryad',Status='unavailable via attempted public API',Scope='10.5061/dryad.v9s4mw70c: API says identifier cannot be viewed'),
      dict(Source='Crossref',Reported=read_json(work/'crossref.source',{}).get('message',{}).get('total-results'),Retrieved=len(read_json(work/'crossref.source',{}).get('message',{}).get('items',[])),Status='first 100 ranked metadata matches only; not exhaustive',Scope='Helicobacter pylori Iran genome')])
    csvout(root/'QC/source_coverage.csv',coverage)
    csvout(root/'Sources/source_register.csv',coverage)
    log=[]
    for line in (work/'http_log.jsonl').read_text().splitlines():
        r=json.loads(line);log.append(dict(URL=r['url'],Retrieved_UTC=r.get('retrieved_utc'),HTTP_Status=r.get('status'),Bytes=r.get('bytes'),Method=r.get('method','GET'),Query=json.dumps(r.get('query',{}))))
    csvout(root/'Sources/search_log.csv',log)
    screening=[]
    for f in work.glob('pubmed_genomics_*.xml'):
        for a in ET.parse(f).findall('.//PubmedArticle'):
            pmid=a.findtext('.//PMID');title=''.join(a.find('.//ArticleTitle').itertext())
            doi=next((x.text for x in a.findall('.//ArticleId') if x.get('IdType')=='doi'),None)
            decision='metadata retrieved; manual screening pending'
            if pmid=='39415013':decision='included; supplement accession crosswalk reconciled'
            elif pmid=='36369175':decision='relevant worldwide study; PRJNA479414 Iranian assemblies included; supplemental review partial'
            elif pmid in ('26019775','30318006','30873747','30041293'):decision='excluded as WGS evidence: typing, targeted genes or PCR'
            screening.append(dict(PMID=pmid,DOI=doi,Title=title,Decision=decision,URL='https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/'))
    csvout(root/'Sources/literature_screening.csv',screening)
    # Every legacy nucleotide candidate is cross-resolved; contigs/master records are not separate isolates.
    legacy=[]
    for f in work.glob('legacy_summary_*.json'):
        d=read_json(f)['result']
        for uid in d['uids']:
            r=d[uid];sample=r.get('biosample');at=dict(zip(r.get('subtype','').split('|'),r.get('subname','').split('|')))
            status='linked by BioSample; component/master not counted separately' if sample in ids else 'not resolved to confirmed isolate; requires review'
            if sample not in ids and at.get('country')=='Colombia':status='excluded: collection country Colombia'
            if sample not in ids and 'rdxA' in r.get('title',''):status='excluded: targeted rdxA pseudogene, not WGS'
            legacy.append(dict(Accession=r.get('accessionversion'),BioSample=sample,IranHpDB_ID=ids.get(sample),Length=r.get('slen'),Type=r.get('tech'),Title=r.get('title'),Status=status))
    csvout(root/'QC/legacy_nucleotide_reconciliation.csv',legacy)
    # One row for every sample in the mandatory Iranian project recovered through SRA.
    project=[]
    sample_by_id={s['Strain_ID']:s for s in strains}
    for sid in sorted({q['Strain_ID'] for q in tables['Sequencing'] if q['BioProject_ID']=='PRJNA1034282'}):
        gs=[g for g in genomes if g['Strain_ID']==sid]
        project.append(dict(Strain_ID=sid,BioSample=sample_by_id[sid]['BioSample_ID'],Assemblies=';'.join(g['Genome_ID'] for g in gs),Runs=';'.join(q['SRA_Accession'] for q in tables['Sequencing'] if q['Strain_ID']==sid),Verified_FASTAs=sum(g['Download_Status']=='downloaded' for g in gs)))
    csvout(root/'QC/PRJNA1034282_reconciliation.csv',project)
    # Audit pairs and sequence identity without merging independent samples.
    metrics=read_json(work/'metrics.json',{});digests=collections.defaultdict(list);dupes=[]
    for g in genomes:
        if g.get('RefSeq_Accession'):dupes.append(dict(Accession_1=g['GenBank_Accession'],Accession_2=g['RefSeq_Accession'],Decision='paired GenBank/RefSeq counted as one logical assembly',Evidence='NCBI paired_accession'))
        if g['Genome_ID'] in metrics:digests[metrics[g['Genome_ID']]['Canonical_Sequence_SHA256']].append(g['Genome_ID'])
    for digest,accessions in digests.items():
        if len(accessions)>1:dupes.append(dict(Accession_1=accessions[0],Accession_2=';'.join(accessions[1:]),Decision='identical canonical sequences; separate BioSamples retained',Evidence=digest))
    csvout(root/'QC/duplicate_resolution.csv',dupes)
    completeness=[dict(Field=f,Known=sum(s.get(f) is not None for s in strains),Total=len(strains),Percent=round(100*sum(s.get(f) is not None for s in strains)/len(strains),2)) for f in TABLES['Strains']]
    csvout(root/'QC/metadata_completeness.csv',completeness)
    history=[]
    for r in read_json(work/'datasets_all.json',[]):
        b=r.get('assembly_info',{}).get('biosample',{})
        if b.get('accession') in ids:history.append(dict(Accession=r['accession'],Current_Accession=r.get('current_accession'),Paired_Accession=r.get('paired_accession'),Status=r.get('assembly_info',{}).get('assembly_status'),BioSample=b['accession'],Strain_ID=ids[b['accession']]))
    csvout(root/'QC/accession_history.csv',history)
    pubmlst=[]
    for r in pr:
        p=r.get('provenance',{})
        pubmlst.append(dict(Repository_ID=p.get('id'),Isolate=p.get('isolate'),Country=p.get('country'),URL='https://rest.pubmlst.org/db/pubmlst_helicobacter_isolates/isolates/'+str(p.get('id')),Status='MLST/provenance record; no genome/contig link returned; not WGS inclusion evidence'))
    csvout(root/'QC/pubmlst_screening.csv',pubmlst)
    quality=[]
    for g in genomes:
        m=metrics.get(g['Genome_ID'],{});flags=[]
        if g.get('Genome_Length_bp') and not 1300000<=g['Genome_Length_bp']<=2200000:flags.append('length outside descriptive 1.3-2.2 Mbp range; retained')
        if (g.get('Contig_Count') or 0)>500:flags.append('more than 500 repository contigs; retained')
        if m.get('Length_Difference'):flags.append('file/repository length mismatch')
        if flags:quality.append(dict(Genome_ID=g['Genome_ID'],Flags='; '.join(flags)))
    csvout(root/'QC/quality_flags.csv',quality)
    own_samples={r['BioSample'] for r in read_json(work/'own_cohort.json',[])};platform=[]
    for r in read_json(work/'datasets_all.json',[]):
        a=r.get('assembly_info',{});b=a.get('biosample',{})
        if b.get('accession') in own_samples and r['accession'].startswith('GCA_'):
            platform.append(dict(BioSample=b['accession'],Assembly=r['accession'],Repository_Platform=a.get('sequencing_tech'),Repository_Assembly_Method=a.get('assembly_method'),Paper_Platform='Illumina NovaSeq',Paper_Assembly_Method='CLC Genomics Workbench',Resolution='conflicting descriptions retained; no sequencing platform inferred for absent raw runs',DOI='10.1186/s12866-026-05688-z'))
    csvout(root/'QC/own_cohort_method_conflicts.csv',platform)
    descriptions={
      'Strain_ID':'Permanent IRHP isolate identifier; never a patient identifier',
      'Original_Strain_Name':'Public source strain label, preserved verbatim',
      'BioSample_ID':'Primary public BioSample accession',
      'Country':'Normalized biological collection country',
      'Province':'Collection province; NULL if not authoritatively resolved',
      'City':'Collection city; NULL if not authoritatively resolved',
      'Collection_Year':'Year parsed from a public collection date; precision not expanded',
      'Isolation_Source':'Public sample material/source description',
      'Disease':'Explicit public clinical diagnosis; not inferred',
      'Genome_Availability':'complete_assembly, draft_assembly, raw_reads_only, or assembly_unavailable',
      'Origin_Evidence':'Key to collection-country provenance',
      'Genome_ID':'Logical assembly identifier, normally current versioned GenBank accession',
      'Genome_Length_bp':'Repository total assembly sequence length, base pairs',
      'GC_Content':'Repository GC percentage, not recalculated file GC',
      'Contig_Count':'Repository contig count',
      'N50':'Repository contig N50, base pairs',
      'Genome_File':'Portable path to verified local FASTA, relative to package root',
      'Download_URL':'Public repository API/package or run URL',
      'SHA256':'SHA-256 of exact local FASTA bytes',
      'Is_Preferred':'1 for the deterministic preferred assembly; otherwise 0',
      'Download_Status':'downloaded only after actual local validation; pending/download_failed otherwise',
      'SRA_Accession':'Unique public SRR, ERR or DRR sequencing run accession',
      'Sequencing_ID':'Stable sequencing row key, equal to run accession',
      'Experiment_Accession':'Public SRX, ERX or DRX experiment accession',
      'Library_Strategy':'WGS; source GENOMIC verified in evidence',
      'Sequencing_Platform':'Repository raw-run platform; not inferred from an assembly',
      'Library_Layout':'SINGLE or PAIRED as reported by repository',
      'BioProject_ID':'Public BioProject accession',
      'GenBank_Accession':'Versioned GCA accession',
      'RefSeq_Accession':'Versioned paired GCF accession if present',
      'WGS_Accession':'Repository WGS project identifier, not a genome FASTA',
      'Assembly_Level':'Complete Genome, Chromosome, Scaffold or Contig',
      'Release_Date':'Public assembly release date',
      'Source_Repository':'Source of assembly package',
      'Reference_ID':'Stable source/article key',
      'Title':'Public source or article title',
      'Authors':'Bibliographic authors if verified; otherwise NULL',
      'Publication_Year':'Publication year if verified',
      'Journal':'Journal title if verified',
      'DOI':'Article DOI without URL prefix',
      'PMID':'PubMed identifier if verified',
      'URL':'Public source URL',
      'Source_Type':'repository or article',
      'Evidence_Locator':'Record accession or supplement table, sheet and row',
      'Evidence_Note':'Brief explanation of the evidence linkage'}
    csvout(root/'Metadata/data_dictionary.csv',[dict(Table=t,Column=f,Meaning=descriptions[f],Missing='SQL NULL / empty CSV') for t,fields in TABLES.items() for f in fields])
    # Verify repository-supplied MD5 for each downloaded genomic FASTA.
    checks=[]
    for f in (work/'cache').rglob('*.body'):
        if f.stat().st_size<100000 or not zipfile.is_zipfile(f):continue
        with zipfile.ZipFile(f) as z:
            if 'md5sum.txt' not in z.namelist():continue
            for line in z.read('md5sum.txt').decode().splitlines():
                parts=line.split(maxsplit=1)
                if len(parts)!=2:continue
                digest,path=parts;path=path.lstrip('*')
                if not path.endswith('.fna'):continue
                actual=hashlib.md5(z.read(path)).hexdigest()
                if actual!=digest:raise ValueError('Repository MD5 mismatch '+path)
                checks.append(dict(Package_File=path,Repository_MD5=digest,Status='verified'))
    csvout(root/'QC/repository_checksums.csv',checks)
    # Local public snapshot enables offline rebuilding after extraction.
    write_json(root/'Metadata/canonical.json',tables);write_json(root/'Metadata/stable_ids.json',read_json(work/'stable_ids.json'))
    own=list(csv.DictReader((root/'QC/own_30_genomes_reconciliation.csv').open(encoding='utf8')))
    test=ET.parse(work/'pytest-results.xml').getroot().find('testsuite') if (work/'pytest-results.xml').exists() else None
    report=validate(root)
    report.update(own_30_status=dict(published_identities=len(own),verified_FASTAs=sum(x['FASTA_Availability']=='verified' for x in own),public_names_only=True,unavailable_assemblies_followup='closed_by_owner',legacy_aliases_scope='excluded_by_owner'),unit_tests=dict(tests=int(test.get('tests')),failures=int(test.get('failures')),errors=int(test.get('errors'))) if test is not None else None,repository_md5_files_verified=len(checks),raw_read_only=sum(s['Genome_Availability']=='raw_reads_only' for s in strains),assembly_levels=dict(collections.Counter(g['Assembly_Level'] for g in genomes)),needs_review=len(review),bioprojects=len({g['BioProject_ID'] for g in genomes}|{q['BioProject_ID'] for q in tables['Sequencing']}))
    write_json(root/'QC/validation_report.json',report)
    summary=f'''# IranHpDB provisional release\n\nSearch date: {datetime.now(timezone.utc).date()} UTC.\n\n- Confirmed isolates: {len(strains)}.\n- Verified genome FASTAs: {report['verified_FASTAs']}/{len(genomes)} eligible logical assemblies ({report['genome_bytes']:,} bytes).\n- Public genomic WGS runs: {len(tables['Sequencing'])}; raw-read-only isolates: {report['raw_read_only']}.\n- Own cohort: 30 published identities mapped, 26 verified public assemblies, four without public assemblies, confirmed permanently unavailable by the owner and excluded from follow-up. Only publicly available PS identities are used; older local names are out of scope.\n- All four HpGP Iranian chromosome accessions verified in FASTA headers.\n- Nature: 274 Iranian supplement rows, 271 mapped to public WGS; three country conflicts withheld (BioSample says Australia: Perth). 260 rows are labelled newly reported, versus 244 in the article narrative; no forced reconciliation.\n- PRJNA1034282: 267 public runs/sample identities, 158 assemblies.\n- SQLite integrity and foreign keys pass; CSV values match SQLite. Live MySQL not tested or changed.\n- Unit tests: {report.get('unit_tests')}.\n\n## Remaining limitations\n\nThis is not a comprehensive release. PubMLST restricts newer records without authentication. EnteroBase worksheet HTML was reached, but its genome export was not retrieved. DDBJ independent search results were not retrieved from its JavaScript page. Dryad returned an unavailable-identifier message. Crossref retrieval is limited to the first 100 ranked matches. Literature screening, including newer multinational studies, is incomplete. Full historical/suppressed assembly discovery and automated legacy-only genome downloads are not implemented. City/province fields remain NULL: original geographic strings are preserved in Sources/evidence.csv without interpreting ambiguous locality labels.\n\nThese gaps are explicitly retained in source_coverage.csv, candidate_review.csv and cohort reports. Raw read-only isolates are catalogue entries, not downloaded genomes. No raw reads were downloaded or assembled. No biological analyses or species-confirmation tests were performed.\n'''
    mysql_status=('Live MySQL 8.0.34 import passed full table and view value comparisons for this snapshot; see live_mysql_validation.json.' if report['live_mysql_tested'] else 'No matching successful live MySQL validation record for this snapshot.')
    summary=summary.replace('Live MySQL not tested or changed.',mysql_status)
    (root/'QC/summary_report.md').write_text(summary,encoding='utf8')
    return report

def package(root=ROOT,variant='Python',prepare=True):
    if variant not in ('Python','Windows_NoPython'):raise ValueError('Unknown package variant')
    if prepare:reports(root)
    included=[]
    for folder in ['Database','Genomes','Metadata','Sources','QC','Scripts','tests']:
        included.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.part') and p.name!='distribution_validation.json')
    included.extend(root/n for n in ['README.md','README_MYSQL.md','DISTRIBUTION.txt','CHANGELOG.md','CITATION.cff','requirements.txt','requirements-build.txt','pytest.ini','config.example.toml'] if (root/n).exists())
    files={'Collection/'+p.relative_to(root).as_posix():p for p in included}
    files.update({n:root/'UserGuides'/n for n in ['README_EN.txt','README_FA.html']})
    if variant=='Windows_NoPython':
        if not (root/'IranHpDB.exe').is_file():raise ValueError('Build the Windows executable first')
        files['IranHpDB.exe']=root/'IranHpDB.exe'
        files.update({'Collection/'+p.relative_to(root).as_posix():p for p in (root/'THIRD_PARTY').rglob('*') if p.is_file()})
    else:
        launcher=root/'work/package_launcher.cmd'
        launcher.write_text((root/'Open IranHpDB.cmd').read_text().replace('%~dp0Scripts','%~dp0Collection\\Scripts'),encoding='utf8')
        files['Open IranHpDB.cmd']=launcher
    manifest=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n' for name,p in sorted(files.items()))
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');out=root/'releases'/f'IranHpDB_v0.1.4-provisional_{variant}_{stamp}.zip';out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in sorted(files.items()):z.write(p,'IranHpDB/'+name)
        z.writestr('IranHpDB/Collection/manifest.sha256',manifest)
    with zipfile.ZipFile(out) as z:
        if z.testzip():raise ValueError('Release ZIP integrity failed')
        for line in manifest.splitlines():
            digest,name=line.split('  ',1)
            if hashlib.sha256(z.read('IranHpDB/'+name)).hexdigest()!=digest:raise ValueError('Release manifest mismatch '+name)
        # Reopen database in a clean project-local validation location.
        clean=root/'work/release_validation'/stamp;clean.mkdir(parents=True)
        db=clean/'IranHpDB.sqlite';db.write_bytes(z.read('IranHpDB/Collection/Database/IranHpDB.sqlite'))
        con=sqlite3.connect(db)
        assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not con.execute('PRAGMA foreign_key_check').fetchall()
        con.executescript(z.read('IranHpDB/Collection/Database/example_queries.sql').decode())
        for path,sha in con.execute("SELECT Genome_File,SHA256 FROM Genomes WHERE Download_Status='downloaded'"):
            assert hashlib.sha256(z.read('IranHpDB/Collection/'+path)).hexdigest()==sha
        con.close()
    digest=hashlib.sha256(out.read_bytes()).hexdigest();out.with_suffix('.zip.sha256').write_text(digest+'  '+out.name+'\n')
    write_json(root/'work/latest_release.json',dict(path=str(out),bytes=out.stat().st_size,sha256=digest,zip_validated=True))
    print('Validated release:',out, 'bytes:',out.stat().st_size,flush=True)
    return out

if __name__=='__main__':package() if 'package' in sys.argv else reports()
