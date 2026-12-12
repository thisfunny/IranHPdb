"""Read-only public HTTP probes; responses stay in project work/ directory."""
import json, platform, shutil, sys, time
from pathlib import Path
from datetime import datetime, timezone
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work' / 'probe'
OUT.mkdir(parents=True, exist_ok=True)
URLS = {
 'taxonomy': 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=taxonomy&id=210',
 'datasets': 'https://api.ncbi.nlm.nih.gov/datasets/v2/genome/taxon/210/dataset_report?page_size=1',
 'ena_fields': 'https://www.ebi.ac.uk/ena/portal/api/returnFields?result=read_run&format=json',
 'ena_search_fields': 'https://www.ebi.ac.uk/ena/portal/api/searchFields?result=read_run&format=json',
 'own_article': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1186/s12866-026-05688-z&format=json',
 'nature_xml': 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11541087/fullTextXML',
 'hpgp_xml': 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10713588/fullTextXML',
}
results = []
for name, url in URLS.items():
    row = dict(name=name,url=url,retrieved_utc=datetime.now(timezone.utc).isoformat())
    try:
        r = requests.get(url, timeout=(15,45))
        row.update(status=r.status_code,bytes=len(r.content))
        (OUT / (name + '.txt')).write_bytes(r.content)
    except requests.RequestException as e:
        row['error'] = str(e)
    results.append(row)
    print(json.dumps(row),flush=True)
    (OUT/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    time.sleep(.4)
(OUT/'environment.json').write_text(json.dumps(dict(python=sys.version,os=platform.platform(),free_bytes=shutil.disk_usage(ROOT).free),indent=2))
