"""Parse public supplement identity mappings, without exporting patient labels."""
import collections,json,re,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import openpyxl
from iranhpdb import ROOT,read_json,write_json,csvout

def sheets(path,header_row):
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    for s in w:
        rows=iter(s.values)
        for _ in range(header_row):headers=next(rows)
        for n,row in enumerate(rows,header_row+1):
            yield s.title,n,{str(k):v for k,v in zip(headers,row) if k is not None}

def prepare():
    folder=ROOT/'work/supplements';mapping=[];nature=[]
    indexed={}
    for sheet,row,d in sheets(folder/'41586_2024_7991_MOESM3_ESM.xlsx',3):
        key=d.get('Id used in this study')
        if key:indexed.setdefault(key,[]).append((sheet,row,d))
    for sheet,row,d in sheets(folder/'41586_2024_7991_MOESM4_ESM.xlsx',3):
        if d.get('Country')!='Iran':continue
        sources=indexed.get(d.get('Id used in this study'),[])
        for ss,sr,source in sources:
            merged=dict(source,Country='Iran',Inclusion_notes=d.get('Inclusion notes'),Source_URL='https://doi.org/10.1038/s41586-024-07991-z',Locator=f'Table 1 {ss} row {sr}; Table 2 {sheet} row {row}')
            nature.append(merged);mapping.append(merged)
    write_json(ROOT/'work/nature_iran.json',nature)
    write_json(ROOT/'work/supplement_mapping.json',mapping)
    # Word table S1 is the authoritative thirty-isolate accession crosswalk.
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    with zipfile.ZipFile(folder/'12866_2026_5688_MOESM2_ESM.docx') as z:
        xml=ET.fromstring(z.read('word/document.xml'))
    own=[]
    for i,tr in enumerate(xml.findall('.//w:tr',ns),1):
        cells=[''.join(tc.itertext()) for tc in tr.findall('w:tc',ns)]
        text=' '.join(cells)
        sample=re.search(r'SAMN\d+',text);strain=re.search(r'\bPS[A-Z]\d+\b',text);assembly=re.search(r'GC[AF]_\d+\.\d+',text)
        if sample and strain:own.append(dict(Public_Strain_Name=strain[0],BioSample=sample[0],Assembly=assembly[0] if assembly else None,Locator=f'Supplementary Table S1 (MOESM2), row {i}'))
    if len({r['BioSample'] for r in own})!=30:raise ValueError('Own cohort table is not 30 unique BioSamples')
    write_json(ROOT/'work/own_cohort.json',own)
    hpgp=[]
    for sheet,row,d in sheets(folder/'41467_2023_43562_MOESM4_ESM.xlsx',2):
        if d.get('Country')=='Iran':hpgp.append(dict(d,Locator=f'Supplementary Data 1, {sheet}, row {row}'))
    write_json(ROOT/'work/hpgp_iran.json',hpgp)
    print('Supplement identities:',len(nature),'Nature Iranian rows;',len(own),'own isolates;',len(hpgp),'HpGP Iranian rows')

def report():
    tables=read_json(ROOT/'work/canonical.json');by_sample={s['BioSample_ID']:s for s in tables['Strains']};by_name=collections.defaultdict(list)
    for s in tables['Strains']:by_name[s['Original_Strain_Name']].append(s)
    gs=collections.defaultdict(list)
    for g in tables['Genomes']:gs[g['Strain_ID']].append(g)
    own=[]
    for r in read_json(ROOT/'work/own_cohort.json',[]):
        s=by_sample.get(r['BioSample']);sid=s['Strain_ID'] if s else None;genomes=gs[sid]
        matching=[g for g in genomes if r['Assembly'] in (g['GenBank_Accession'],g['RefSeq_Accession'])] if r['Assembly'] else []
        own.append(dict(Public_Strain_Name=r['Public_Strain_Name'],IranHpDB_ID=sid,BioProject=';'.join(sorted({g['BioProject_ID'] for g in genomes if g['BioProject_ID']})),BioSample=r['BioSample'],GCA_GCF=';'.join(g['Genome_ID'] for g in genomes),WGS_Accession=';'.join(g['WGS_Accession'] for g in genomes if g['WGS_Accession']),SRA_Runs=';'.join(q['SRA_Accession'] for q in tables['Sequencing'] if q['Strain_ID']==sid),DOI='10.1186/s12866-026-05688-z',Evidence_Description=r['Locator'],Mapping_Status='public PS identity and assembly confirmed' if matching else 'historical public identity; no public assembly; follow-up closed by owner',FASTA_Availability='verified' if any(g['Download_Status']=='downloaded' for g in genomes) else 'unavailable'))
    csvout(ROOT/'QC/own_30_genomes_reconciliation.csv',own)
    csvout(ROOT/'QC/own_public_PS_genomes.csv',[r for r in own if r['FASTA_Availability']=='verified'])
    nature=[]
    for r in read_json(ROOT/'work/nature_iran.json',[]):
        s=by_sample.get(r.get('BioSample'));sid=s['Strain_ID'] if s else None
        nature.append(dict(Study_ID=r.get('Id used in this study'),Strain_Name=r.get('Strain name'),BioSample=r.get('BioSample'),Assembly_Accession=r.get('Assembly accession'),Enterobase_Barcode=r.get('Enterobase assembly barcode'),BioProject=r.get('BioProject ID'),Paper_Availability=r.get('Availability'),Paper_Inclusion=r.get('Inclusion_notes'),IranHpDB_ID=sid,Verified_FASTAs=sum(g['Download_Status']=='downloaded' for g in gs[sid]),Status='confirmed public WGS' if s else 'needs accession resolution',Evidence=r['Locator']))
    csvout(ROOT/'QC/nature_cohort_reconciliation.csv',nature)
    hp=[]
    for r in read_json(ROOT/'work/hpgp_iran.json',[]):
        matches=by_name[r['HpGP ID']]
        matching=[]
        for s in matches:
            for g in gs[s['Strain_ID']]:
                if g['BioProject_ID']=='PRJNA529500' and g.get('Genome_File'):
                    header=(ROOT/g['Genome_File']).open().readline()
                    if r['GenBank Accession ID']+'.' in header:matching.append(s)
        hp.append(dict(Strain_Name=r['HpGP ID'],Chromosome_Accession=r['GenBank Accession ID'],IranHpDB_ID=';'.join(s['Strain_ID'] for s in matching),Evidence=r['Locator'],Status='confirmed by chromosome accession in verified FASTA and PRJNA529500 metadata' if matching else 'needs review'))
    csvout(ROOT/'QC/hpgp_cohort_reconciliation.csv',hp)
    # Add article links only where a public accession proves membership.
    articles=[('OWN2026','Expanding resistance databases: integrating efflux pump genes for accurate genomic prediction in Helicobacter pylori','10.1186/s12866-026-05688-z',2026,[(r['IranHpDB_ID'],r['Evidence_Description']) for r in own]),('NATURE2024','An ancient ecospecies of Helicobacter pylori','10.1038/s41586-024-07991-z',2024,[(r['IranHpDB_ID'],r['Evidence']) for r in nature]),('HPGP2023','The Helicobacter pylori Genome Project: insights into H. pylori population structure from analysis of a worldwide collection of complete genomes','10.1038/s41467-023-43562-y',2023,[(r['IranHpDB_ID'],r['Evidence']) for r in hp])]
    existing={r['Reference_ID'] for r in tables['References']};pairs={(r['Strain_ID'],r['Reference_ID']) for r in tables['Strain_References']}
    for rid,title,doi,year,links in articles:
        if rid not in existing:tables['References'].append(dict(Reference_ID=rid,Title=title,Publication_Year=year,DOI=doi,URL='https://doi.org/'+doi,Source_Type='article'))
        for sid,loc in links:
            if sid and (sid,rid) not in pairs:
                tables['Strain_References'].append(dict(Strain_ID=sid,Reference_ID=rid,Evidence_Locator=loc,Evidence_Note='Explicit accession mapping in public supplement'));pairs.add((sid,rid))
    write_json(ROOT/'work/canonical.json',tables)
    print('Own:',len(own),'published identities;',sum(r['FASTA_Availability']=='verified' for r in own),'with FASTA; public PS names only; unavailable assemblies excluded from follow-up')
    print('Nature:',len(nature),'rows;',sum(bool(r['IranHpDB_ID']) for r in nature),'mapped to public WGS')

if __name__=='__main__':
    import sys
    prepare() if 'prepare' in sys.argv else report()
