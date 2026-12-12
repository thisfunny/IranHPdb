import csv
import hashlib
import sqlite3
import sys
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
from browser import Collection,export_rows

@pytest.fixture
def collection():
    c=Collection()
    yield c
    c.db.close()

def test_real_filters_and_readonly(collection):
    assert collection.counts()==(320,211,267)
    assert len(collection.rows())==320
    assert len(collection.rows(availability='available'))==211
    assert len(collection.rows(availability='raw_reads_only'))==109
    assert len(collection.rows(availability='complete_assembly'))==4
    assert collection.rows(search="%' OR 1=1 --")==[]
    assert collection.rows(search='%')==[]
    row=collection.rows()[0]
    assert any(r['Strain_ID']==row['Strain_ID'] for r in collection.rows(row['BioSample_ID']))
    with pytest.raises(sqlite3.OperationalError):collection.db.execute('DELETE FROM Strains')

def test_copy_preserves_bytes_and_refuses_overwrite(collection,tmp_path):
    sid=collection.rows(availability='available')[0]['Strain_ID']
    g=collection.genomes(sid)[0]
    assert collection.copy_genomes([sid],tmp_path)==1
    target=tmp_path/Path(g['Genome_File']).name
    assert hashlib.sha256(target.read_bytes()).hexdigest()==g['SHA256']
    assert collection.copy_genomes([sid],tmp_path)==1
    target.write_bytes(b'existing user file')
    with pytest.raises(ValueError,match='already exists'):collection.copy_genomes([sid],tmp_path)
    assert target.read_bytes()==b'existing user file'
    with pytest.raises(ValueError):collection.path(dict(g,Genome_File='../README.md'))

def test_export_and_checks(collection,tmp_path):
    path=tmp_path/'results.csv'
    rows=collection.rows()[:2]
    rows[0]['Original_Strain_Name']='=1+1'
    export_rows(path,rows)
    with path.open(encoding='utf-8-sig',newline='') as f:out=list(csv.DictReader(f))
    assert len(out)==2 and out[0]['Original_Strain_Name']=="'=1+1"
    script=(ROOT/'Database/check_import.sql').read_text()
    for stmt in script.split(';'):
        if stmt.strip():collection.db.execute(stmt).fetchall()
