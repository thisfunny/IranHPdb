"""Authorized local MySQL setup. Credentials stay in memory; never logged."""
import collections
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import queue
import sqlite3
import threading
import tkinter as tk
from tkinter import ttk
import mysql.connector
from iranhpdb import TABLES

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'QC/live_mysql_validation.json'

def normalized(value):
    if isinstance(value,(int,float,Decimal)):return Decimal(str(value)).normalize()
    return value

def validate(connection):
    local=sqlite3.connect((ROOT/'Database/IranHpDB.sqlite').as_uri()+'?mode=ro',uri=True)
    cursor=connection.cursor()
    counts={}
    try:
        for table in [*TABLES,'Master_Inventory','All_Assemblies']:
            cursor.execute(f'SELECT * FROM `{table}`')
            columns=[d[0] for d in cursor.description]
            quoted=','.join(f'`{c}`' for c in columns)
            expected=local.execute(f'SELECT {quoted} FROM `{table}`').fetchall()
            actual=cursor.fetchall()
            rows=lambda data:collections.Counter(tuple(normalized(v) for v in row) for row in data)
            if rows(actual)!=rows(expected):raise ValueError(f'Full value comparison failed: {table}')
            counts[table]=len(actual)
        cursor.execute('SELECT @@foreign_key_checks')
        if cursor.fetchone()[0]!=1:raise ValueError('Foreign key enforcement is not enabled')
        return dict(counts=counts,all_table_and_view_values_match_sqlite=True,foreign_keys_enabled=True)
    finally:cursor.close();local.close()

def setup(username,password,progress):
    report=dict(status='connecting',host='127.0.0.1',port=3306,created_schemas=[],validated_schemas={},started_utc=datetime.now(timezone.utc).isoformat())
    def save():REPORT.write_text(json.dumps(report,indent=2),encoding='utf8')
    save();connection=None
    try:
        connection=mysql.connector.connect(host='127.0.0.1',port=3306,user=username,password=password,connection_timeout=10,autocommit=True)
        cursor=connection.cursor()
        cursor.execute('SELECT VERSION()');report['server_version']=cursor.fetchone()[0]
        cursor.execute('SHOW DATABASES');existing={r[0].casefold() for r in cursor.fetchall()}
        validation='IranHpDB_validation_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
        sql=(ROOT/'Database/IranHpDB.sql').read_text(encoding='utf8')
        report['sql_sha256']=hashlib.sha256(sql.encode('utf8')).hexdigest()
        report['sqlite_sha256']=hashlib.sha256((ROOT/'Database/IranHpDB.sqlite').read_bytes()).hexdigest()
        # Our generated export has hex-encoded text and no semicolons inside literals.
        statements=[s.strip() for s in sql.split(';') if s.strip()]
        for name in [validation,'IranHpDB']:
            if name.casefold() in existing:
                report['production_status']='existing_schema_preserved';save();break
            progress.put('Creating and importing '+name+'…')
            cursor.execute(f'CREATE DATABASE `{name}` CHARACTER SET utf8mb4')
            report['created_schemas'].append(name);report['status']='importing';save()
            cursor.execute(f'USE `{name}`')
            for statement in statements:cursor.execute(statement)
            connection.commit()
            progress.put('Comparing every table and view in '+name+'…')
            report['validated_schemas'][name]=validate(connection);save()
            if name=='IranHpDB':report['production_status']='created_and_validated'
        report['status']='passed';report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        progress.put('DONE')
    except Exception as exc:
        # Keep server messages and credentials out of persistent logs.
        report['status']='failed';report['error_type']=type(exc).__name__
        report['error_number']=getattr(exc,'errno',None);save()
        progress.put('ERROR: '+type(exc).__name__+' (code '+str(getattr(exc,'errno','n/a'))+'). No existing schemas were changed. Newly created partial schemas, if any, were preserved for inspection.')
    finally:
        if connection:connection.close()

def main():
    window=tk.Tk();window.title('IranHpDB — MySQL setup');window.geometry('620x350')
    frame=ttk.Frame(window,padding=24);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Connect to your local MySQL server',font=('Segoe UI',16,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Server: 127.0.0.1:3306\nCreates new databases only. Existing databases are preserved.\nYour password stays in memory and is never saved.',wraplength=560).pack(anchor='w',pady=12)
    username=tk.StringVar(value='root');password=tk.StringVar();status=tk.StringVar(value='Enter your MySQL account details here, then click Create and validate.')
    ttk.Label(frame,text='MySQL username').pack(anchor='w');ttk.Entry(frame,textvariable=username).pack(fill='x')
    ttk.Label(frame,text='MySQL password').pack(anchor='w');entry=ttk.Entry(frame,textvariable=password,show='•');entry.pack(fill='x')
    messages=queue.Queue();running=[False]
    def start():
        if running[0]:return
        running[0]=True;button.state(['disabled']);status.set('Connecting…')
        secret=password.get();password.set('')
        threading.Thread(target=setup,args=(username.get(),secret,messages),daemon=True).start()
    button=ttk.Button(frame,text='Create and validate',command=start);button.pack(anchor='w',pady=12)
    ttk.Label(frame,textvariable=status,wraplength=560).pack(anchor='w')
    def poll():
        while not messages.empty():
            message=messages.get()
            if message=='DONE':
                status.set('Validation finished. You can close this window. Results are saved in QC/live_mysql_validation.json.');running[0]=False
            elif message.startswith('ERROR:'):
                status.set(message);running[0]=False;button.state(['!disabled'])
            else:status.set(message)
        window.after(200,poll)
    def close():
        if running[0]:status.set('Please wait for the current import to finish before closing.');return
        window.destroy()
    window.protocol('WM_DELETE_WINDOW',close);entry.focus_set();poll();window.mainloop()

if __name__=='__main__':main()
