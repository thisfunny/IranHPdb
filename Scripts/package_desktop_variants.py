"""Produce verified Python and bundled Windows distributions with identical data."""
import hashlib,json,os,subprocess,zipfile
from pathlib import Path
from datetime import datetime,timezone
from release import ROOT,package

def main():
    subprocess.run([str(ROOT/'IranHpDB.exe'),'--self-test',str(ROOT/'QC/desktop_browser_validation.json')],cwd=ROOT,check=True,timeout=90)
    source=package(variant='Python')
    bundled=package(variant='Windows_NoPython',prepare=False)
    with zipfile.ZipFile(source) as a,zipfile.ZipFile(bundled) as b:
        common=[n for n in a.namelist() if n.startswith(('IranHpDB/Collection/Database/','IranHpDB/Collection/Genomes/','IranHpDB/Collection/Metadata/'))]
        for archive,launcher in [(a,'Open IranHpDB.cmd'),(b,'IranHpDB.exe')]:
            top={n.split('/')[1] for n in archive.namelist()}
            assert top=={'Collection','README_EN.txt','README_FA.html',launcher},top
            assert 'dir="rtl"' in archive.read('IranHpDB/README_FA.html').decode('utf8')
        for name in common:
            if hashlib.sha256(a.read(name)).digest()!=hashlib.sha256(b.read(name)).digest():raise ValueError('Distribution data differs: '+name)
        if any(n.endswith('.exe') for n in a.namelist()):raise ValueError('Python variant unexpectedly includes executable')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        stage=ROOT/'work'/('Portable app test '+stamp);stage.mkdir()
        b.extractall(stage)
        python_stage=stage/'Python edition';a.extractall(python_stage)
    app=stage/'IranHpDB/IranHpDB.exe';result=stage/'selftest.json'
    env=dict(os.environ)
    env['PATH']=str(Path(os.environ['SystemRoot'])/'System32')
    for key in ('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV'):env.pop(key,None)
    subprocess.run([str(app),'--self-test',str(result)],env=env,cwd=stage,check=True,timeout=90)
    test=json.loads(result.read_text(encoding='utf8'))
    if test['status']!='passed' or test['frozen'] is not True:raise ValueError('Bundled app verification failed')
    import sys
    python_result=stage/'python-selftest.json'
    subprocess.run([sys.executable,str(python_stage/'IranHpDB/Collection/Scripts/browser.py'),'--self-test',str(python_result)],cwd=stage,check=True,timeout=90)
    source_test=json.loads(python_result.read_text(encoding='utf8'))
    assert source_test['status']=='passed' and not source_test['frozen']
    report=dict(status='passed',python_zip=str(source),windows_zip=str(bundled),identical_data_files=len(common),bundled_app_test=test,environment='PATH contained only Windows System32; no PYTHONHOME, PYTHONPATH or VIRTUAL_ENV',limitation='Tested on this Windows 11 x64 computer; not tested on a separate clean PC',completed_utc=datetime.now(timezone.utc).isoformat())
    report['python_app_test']=source_test
    report['top_level_layout']='launcher, README_EN.txt, README_FA.html, Collection/'
    (ROOT/'QC/distribution_validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    (ROOT/'releases/latest_variants.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
