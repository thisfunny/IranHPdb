"""Checkpointed public metadata discovery. No raw sequence downloads."""
import csv, hashlib, json, random, time, sys
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
CACHE=WORK/'cache'
SESSION=requests.Session()
SESSION.headers['User-Agent']='IranHpDB public genome curation/0.1'

def get(url,params=None):
    CACHE.mkdir(parents=True,exist_ok=True)
    prepared=requests.Request('GET',url,params=params).prepare().url
    key=hashlib.sha256(prepared.encode()).hexdigest()
    path=CACHE/(key+'.body')
    if path.exists(): return path.read_bytes()
    last=None
    for attempt in range(4):
        time.sleep(.4)
        stamp=datetime.now(timezone.utc).isoformat()
        try:
            r=SESSION.get(prepared,timeout=(15,90))
            entry=dict(url=prepared,retrieved_utc=stamp,status=r.status_code,bytes=len(r.content),cache=path.name)
            with (WORK/'http_log.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(entry)+'\n')
            if r.status_code in (429,500,502,503,504):
                last='HTTP '+str(r.status_code)
                time.sleep(min(60,float(r.headers.get('Retry-After',2**attempt))+random.random()))
                continue
            r.raise_for_status()
            path.write_bytes(r.content)
            return r.content
        except requests.RequestException as e:
            last=e
            with (WORK/'http_log.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(url=prepared,retrieved_utc=stamp,error=str(e)))+'\n')
            time.sleep(2**attempt+random.random())
    raise RuntimeError(f'Request failed: {prepared}: {last}')

def save(name,obj):
    WORK.mkdir(parents=True,exist_ok=True)
    (WORK/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')

def datasets():
    reports=[]; token=None; page=0
    while True:
        p={'page_size':1000}
        if token:p['page_token']=token
        data=json.loads(get('https://api.ncbi.nlm.nih.gov/datasets/v2/genome/taxon/210/dataset_report',p))
        reports.extend(data.get('reports',[])); page+=1
        print('Datasets',page,len(reports),'/',data.get('total_count'),flush=True)
        token=data.get('next_page_token')
        if not token:break
    save('datasets_all',reports)
    save('datasets_count',dict(reported=data.get('total_count'),retrieved=len(reports)))

def esearch(db,term):
    ids=[];start=0
    while True:
        d=json.loads(get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi',dict(db=db,term=term,retmode='json',retmax=500,retstart=start)))['esearchresult']
        batch=d.get('idlist',[]);ids.extend(batch)
        if len(ids)>=int(d['count']) or not batch:break
        start+=len(batch)
    return dict(query=term,reported=int(d['count']),retrieved=len(ids),ids=ids)

def entrez():
    geography='(Iran OR Iranian OR Tehran OR Teheran OR Mashhad OR Shiraz OR Isfahan OR Tabriz OR Kerman OR Sari OR Yazd OR Ardabil)'
    for db in ('biosample','bioproject','sra','nuccore','pubmed'):
        term=f'"Helicobacter pylori" AND {geography}'
        d=esearch(db,term);save('ncbi_'+db,d)
        print(db,d['retrieved'],'/',d['reported'],flush=True)
        if db in ('biosample','bioproject','sra'):
            for i in range(0,len(d['ids']),100):
                data=get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',dict(db=db,id=','.join(d['ids'][i:i+100]),retmode='xml'))
                (WORK/f'{db}_{i}.xml').write_bytes(data)
    for project in ('PRJNA1034282','PRJNA1034283','PRJNA529500'):
        for db in ('biosample','sra','nuccore','assembly'):
            d=esearch(db,project);save(project+'_'+db,d)
            print(project,db,d['retrieved'],flush=True)

def ena():
    for result in ('sample','read_run','assembly','wgs_set'):
        fields=json.loads(get('https://www.ebi.ac.uk/ena/portal/api/returnFields',dict(result=result,format='json')))
        search=json.loads(get('https://www.ebi.ac.uk/ena/portal/api/searchFields',dict(result=result,format='json')))
        save('ena_'+result+'_fields',fields);save('ena_'+result+'_search_fields',search)
        available={r['columnId'] for r in fields}
        desired='accession,sample_accession,secondary_sample_accession,study_accession,secondary_study_accession,run_accession,experiment_accession,scientific_name,tax_id,country,collection_date,strain,isolate,sample_alias,sample_title,assembly_accession,assembly_name,assembly_level,genome_representation,library_strategy,library_source,library_layout,instrument_platform,fastq_ftp,submitted_ftp,assembly_type,description'.split(',')
        selected=','.join(f for f in desired if f in available)
        query='tax_tree(210)'
        # Global metadata only; avoids losing Iranian records with missing country.
        data=json.loads(get('https://www.ebi.ac.uk/ena/portal/api/search',dict(result=result,query=query,fields=selected,format='json',limit=0)))
        save('ena_'+result,data)
        print('ENA',result,len(data),flush=True)

def literature():
    queries=['"Helicobacter pylori" AND (Iran OR Iranian) AND (genome OR genomic OR sequencing)', 'DOI:10.1186/s12866-026-05688-z', 'AUTH_LAST:"Najafi Disfani"']
    for idx,q in enumerate(queries):
        cursor='*';results=[]
        while True:
            d=json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',dict(query=q,format='json',pageSize=100,cursorMark=cursor)))
            rows=d.get('resultList',{}).get('result',[]);results.extend(rows)
            nxt=d.get('nextCursorMark')
            if len(results)>=d.get('hitCount',0) or not rows or nxt==cursor:break
            cursor=nxt
        save('literature_'+str(idx),dict(query=q,reported=d.get('hitCount'),results=results))
        print('literature',idx,len(results),flush=True)
    urls={
      'nature':'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11541087/fullTextXML',
      'hpgp':'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10713588/fullTextXML',
      'own':'https://link.springer.com/article/10.1186/s12866-026-05688-z',
      'zenodo':'https://zenodo.org/api/records/10048320',
      'enterobase':'https://enterobase.warwick.ac.uk/a/108555',
      'pubmlst':'https://rest.pubmlst.org/db/pubmlst_hpylori_isolates',
      'ddbj':'https://www.ddbj.nig.ac.jp/',
      'crossref':'https://api.crossref.org/works?query=Helicobacter%20pylori%20Iran%20genome&rows=100'}
    for name,url in urls.items():
        try:
            data=get(url);(WORK/(name+'.source')).write_bytes(data)
            print(name,len(data),flush=True)
        except Exception as e:save(name+'_error',dict(url=url,error=str(e)))

def supplements():
    from html.parser import HTMLParser
    from urllib.parse import urljoin
    class Links(HTMLParser):
        def __init__(self):super().__init__();self.links=[]
        def handle_starttag(self,tag,attrs):
            if tag=='a':
                href=dict(attrs).get('href','')
                if 'MOESM' in href:self.links.append(href)
    pages={
      'nature':'https://www.nature.com/articles/s41586-024-07991-z',
      'hpgp':'https://www.nature.com/articles/s41467-023-43562-y',
      'own':'https://link.springer.com/article/10.1186/s12866-026-05688-z'}
    folder=WORK/'supplements';folder.mkdir(exist_ok=True)
    for name,url in pages.items():
        try:
            html=get(url).decode();(WORK/(name+'.html')).write_text(html,encoding='utf-8')
            p=Links();p.feed(html)
            for link in sorted(set(p.links)):
                if not any(x in link.lower() for x in ('.xlsx','.docx')):continue
                full=urljoin(url,link); filename=link.split('/')[-1]
                data=get(full);(folder/filename).write_bytes(data)
                print('supplement',name,filename,len(data),flush=True)
        except Exception as e:save(name+'_supplement_error',dict(url=url,error=str(e)))
    d=esearch('biosample','parastoo saniee');save('own_biosamples',d)
    if d['ids']:
        (WORK/'own_biosamples.xml').write_bytes(get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',dict(db='biosample',id=','.join(d['ids']),retmode='xml')))
    print('Own BioSamples',d['retrieved'],flush=True)

def additional():
    routes={
      'zenodo':'https://zenodo.org/api/records/10048320',
      'enterobase':'https://enterobase.warwick.ac.uk/a/108555',
      'pubmlst':'https://rest.pubmlst.org/db/pubmlst_hpylori_isolates',
      'ddbj':'https://www.ddbj.nig.ac.jp/',
      'crossref':'https://api.crossref.org/works?query=Helicobacter%20pylori%20Iran%20genome&rows=100',
      'ena_count_sample':'https://www.ebi.ac.uk/ena/portal/api/count?result=sample&query=tax_tree(210)',
      'ena_count_read_run':'https://www.ebi.ac.uk/ena/portal/api/count?result=read_run&query=tax_tree(210)',
      'ena_count_assembly':'https://www.ebi.ac.uk/ena/portal/api/count?result=assembly&query=tax_tree(210)',
      'ena_count_wgs_set':'https://www.ebi.ac.uk/ena/portal/api/count?result=wgs_set&query=tax_tree(210)'}
    for name,url in routes.items():
        try:
            data=get(url);(WORK/(name+'.source')).write_bytes(data);print(name,len(data),flush=True)
        except Exception as e:save(name+'_error',dict(url=url,error=str(e)))
    query='"Helicobacter pylori" AND (Iran OR Iranian) AND (genome OR genomic OR "whole genome sequencing")'
    d=esearch('pubmed',query);save('pubmed_genomics',d)
    for i in range(0,len(d['ids']),100):
        (WORK/f'pubmed_genomics_{i}.xml').write_bytes(get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',dict(db='pubmed',id=','.join(d['ids'][i:i+100]),retmode='xml')))
    query='txid210[Organism:exp] AND (Iran OR Iranian) AND (wgs[Properties] OR "complete genome"[Title] OR "complete sequence"[Title])'
    d=esearch('nuccore',query);save('legacy_wgs',d)
    for i in range(0,len(d['ids']),200):
        data=get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi',dict(db='nuccore',id=','.join(d['ids'][i:i+200]),retmode='json'))
        (WORK/f'legacy_summary_{i}.json').write_bytes(data)
    print('Additional literature and legacy queries complete',flush=True)

def followups():
    routes={
      'pubmlst_index':'https://rest.pubmlst.org/db',
      'dryad':'https://datadryad.org/api/v2/datasets/doi%3A10.5061%2Fdryad.v9s4mw70c',
      'outofafrica':'https://www.nature.com/articles/s41467-022-34475-3',
      'global2026':'https://doi.org/10.1016/j.meegid.2026.105990',
      'europepmc_retry':'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=Helicobacter%20pylori%20Iran%20genome&format=json&pageSize=100',
      'ddbj_search':'https://ddbj.nig.ac.jp/search/entry?query=Helicobacter%20pylori%20Iran',
      'pubmlst_corrected':'https://rest.pubmlst.org/db/pubmlst_helicobacter_isolates'}
    for name,url in routes.items():
        try:
            data=get(url);(WORK/(name+'.source')).write_bytes(data);print(name,len(data),flush=True)
        except Exception as e:save(name+'_error',dict(url=url,error=str(e)))

def final_sources():
    import re
    base='https://rest.pubmlst.org/db/pubmlst_helicobacter_isolates'
    fields=json.loads(get(base+'/fields'));save('pubmlst_fields',fields)
    if not any(f['name']=='country' for f in fields):raise ValueError('PubMLST country field unavailable')
    url=base+'/isolates/search?return_all=1';body={'field.country':'Iran'}
    response=SESSION.post(url,json=body,timeout=(15,90));response.raise_for_status();d=response.json();save('pubmlst_iran_search',d)
    with (WORK/'http_log.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(url=url,method='POST',query=body,status=response.status_code,retrieved_utc=datetime.now(timezone.utc).isoformat()))+'\n')
    rows=[]
    for url in d.get('isolates',[]):
        rows.append(json.loads(get(url)))
    save('pubmlst_iran_records',rows);print('PubMLST',len(rows),'/',d.get('records'),flush=True)
    d=json.loads((WORK/'europepmc_retry.source').read_text());rows=d['resultList']['result'];total=d['hitCount']
    while len(rows)<total and d.get('nextPageUrl'):
        d=json.loads(get(d['nextPageUrl']));batch=d['resultList']['result']
        if not batch:break
        rows.extend(batch);print('Europe PMC',len(rows),'/',total,flush=True)
    save('europepmc_completed',dict(reported=total,retrieved=len(rows),results=rows))
    html=(WORK/'outofafrica.source').read_text()
    for url in set(re.findall(r'href="([^"]+MOESM[^"]+\.xlsx)"',html)):
        (WORK/'supplements'/url.split('/')[-1]).write_bytes(get(url))
    d=json.loads((WORK/'zenodo.source').read_text())
    for f in d.get('files',[]):
        if f['key'].endswith('.xlsx'):(WORK/'supplements'/f['key']).write_bytes(get(f['links']['self']))
    print('Final source retrieval complete',flush=True)

if __name__=='__main__':
    tasks={'datasets':datasets,'entrez':entrez,'ena':ena,'literature':literature,'supplements':supplements,'additional':additional,'followups':followups,'final_sources':final_sources}
    for name in sys.argv[1:] or tasks:
        try:tasks[name]()
        except Exception as e:
            save(name+'_error',dict(error=str(e)))
            print(name,'ERROR',str(e),flush=True)
