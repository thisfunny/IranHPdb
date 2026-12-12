"""Rebuild Windows x64 portable executable using requirements-build.txt."""
import importlib.metadata
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def notices():
    folder=ROOT/'THIRD_PARTY';folder.mkdir(exist_ok=True)
    shutil.copy2(Path(sys.base_prefix)/'LICENSE.txt',folder/'Python-LICENSE.txt')
    tk=Path(sys.base_prefix)/'tcl/tk8.6/license.terms'
    if tk.exists():shutil.copy2(tk,folder/'Tk-license.terms')
    dist=importlib.metadata.distribution('pyinstaller')
    for file in dist.files:
        if 'license' in str(file).lower() or 'copying' in str(file).lower():
            src=Path(dist.locate_file(file))
            if src.is_file():shutil.copy2(src,folder/('PyInstaller-'+src.name))
    (folder/'NOTICE.txt').write_text('IranHpDB.exe bundles CPython 3.12.2 and its standard-library components, including Tcl/Tk and SQLite, using PyInstaller 6.22.3. Python-LICENSE.txt includes third-party notices. PyInstaller has a bootloader exception for bundled applications; see its included license. Genomes retain their source terms; see README.md.\n',encoding='utf8')

if __name__=='__main__':
    if '--notices-only' not in sys.argv:
        env=dict(os.environ,PYINSTALLER_CONFIG_DIR=str(ROOT/'work/pyinstaller-cache'))
        subprocess.run([sys.executable,'-m','PyInstaller','--onefile','--windowed','--name','IranHpDB','--distpath',str(ROOT),'--workpath',str(ROOT/'work/pyinstaller'),'--specpath',str(ROOT/'work/pyinstaller'),'--noconfirm',str(ROOT/'Scripts/browser.py')],env=env,cwd=ROOT,check=True)
    notices()
