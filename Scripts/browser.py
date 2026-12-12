"""IranHpDB offline desktop browser. The database is always opened read-only."""
import csv,hashlib,os,shutil,sqlite3,subprocess,sys,webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox,filedialog

ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]
if (ROOT/'Collection/Database/IranHpDB.sqlite').is_file():ROOT=ROOT/'Collection'
LABELS={'All isolates':None,'Genome available':'available','Complete genome':'complete_assembly','Draft genome':'draft_assembly','Raw reads only':'raw_reads_only'}

class Collection:
    def __init__(self,root=ROOT):
        self.root=Path(root).resolve()
        self.db=sqlite3.connect((self.root/'Database/IranHpDB.sqlite').as_uri()+'?mode=ro',uri=True)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA query_only=ON')
    def rows(self,search='',availability=None,disease=None):
        sql='SELECT * FROM Master_Inventory WHERE 1=1';args=[]
        if search.strip():
            term='%'+search.strip().replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
            fields=['Strain_ID','Original_Strain_Name','BioSample_ID','GenBank_Accession','RefSeq_Accession','BioProject_ID']
            sql+=' AND ('+' OR '.join(f"COALESCE({f},'') LIKE ? ESCAPE '\\'" for f in fields)+')';args.extend([term]*len(fields))
        if availability=='available':sql+=" AND Download_Status='downloaded'"
        elif availability:sql+=' AND Genome_Availability=?';args.append(availability)
        if disease=='Not recorded':sql+=" AND (Disease IS NULL OR Disease='')"
        elif disease and disease!='All diagnoses':sql+=' AND LOWER(Disease)=LOWER(?)';args.append(disease)
        return [dict(r) for r in self.db.execute(sql+' ORDER BY Strain_ID',args)]
    def genomes(self,sid):return [dict(r) for r in self.db.execute('SELECT * FROM Genomes WHERE Strain_ID=? ORDER BY Is_Preferred DESC,Genome_ID',(sid,))]
    def runs(self,sid):return [dict(r) for r in self.db.execute('SELECT * FROM Sequencing WHERE Strain_ID=?',(sid,))]
    def references(self,sid):return [dict(r) for r in self.db.execute('SELECT r.Title,r.URL,s.Evidence_Locator FROM `References` r JOIN Strain_References s ON r.Reference_ID=s.Reference_ID WHERE s.Strain_ID=?',(sid,))]
    def counts(self):return tuple(self.db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('Strains','Genomes','Sequencing'))
    def path(self,g):
        if g.get('Download_Status')!='downloaded' or not g.get('Genome_File'):raise ValueError('This record has no downloaded genome.')
        p=(self.root/g['Genome_File']).resolve()
        if not p.is_relative_to(self.root/'Genomes') or not p.is_file():raise ValueError('Genome file is missing or its path is invalid. Keep the complete IranHpDB folder together.')
        return p
    def copy_genomes(self,sids,destination):
        dest=Path(destination).resolve();plan=[]
        if not dest.is_dir():raise ValueError('Choose an existing destination folder.')
        for sid in dict.fromkeys(sids):
            for g in self.genomes(sid):
                if g['Download_Status']!='downloaded':continue
                src=self.path(g);target=dest/src.name
                if hashlib.sha256(src.read_bytes()).hexdigest()!=g['SHA256']:raise ValueError('Checksum failed: '+src.name)
                if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()!=g['SHA256']:raise ValueError('A different file already exists: '+target.name+'; nothing was overwritten.')
                plan.append((src,target,g['SHA256']))
        for src,target,digest in plan:
            if src!=target and not target.exists():
                with target.open('xb') as out,src.open('rb') as inp:shutil.copyfileobj(inp,out)
            if hashlib.sha256(target.read_bytes()).hexdigest()!=digest:raise ValueError('Copy checksum failed: '+target.name)
        return len(plan)

def export_rows(path,rows):
    fields=['Strain_ID','Original_Strain_Name','BioSample_ID','Genome_Availability','Assembly_Level','Genome_Length_bp','Disease','Collection_Year','GenBank_Accession','Genome_File']
    def safe(v):
        if v is None:return ''
        return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows({k:safe(r.get(k)) for k in fields} for r in rows)

class Browser:
    def __init__(self,window,collection):
        self.window=window;self.collection=collection;self.visible=[];self.pending=None
        window.title('IranHpDB | Offline genome collection');window.geometry('1180x790');window.minsize(900,650);window.configure(bg='#eef3f6')
        style=ttk.Style(window);style.theme_use('clam')
        style.configure('TFrame',background='#eef3f6');style.configure('TLabel',background='#eef3f6',font=('Segoe UI',10));style.configure('TButton',font=('Segoe UI',10),padding=(10,6))
        style.configure('Treeview',font=('Segoe UI',10),rowheight=29,background='white',fieldbackground='white');style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'))
        head=tk.Frame(window,bg='#173749',padx=24,pady=18);head.pack(fill='x')
        tk.Label(head,text='IranHpDB',fg='white',bg='#173749',font=('Segoe UI',26,'bold')).pack(anchor='w')
        tk.Label(head,text='Public Iranian H. pylori genomes • Offline collection • Provisional dataset',fg='#c9e4eb',bg='#173749',font=('Segoe UI',11)).pack(anchor='w')
        body=ttk.Frame(window,padding=20);body.pack(fill='both',expand=True)
        counts=collection.counts();self.overview=ttk.Label(body,text=f'{counts[0]} isolates     |     {counts[1]} genome files',font=('Segoe UI',13,'bold'));self.overview.pack(anchor='w',pady=(0,14))
        controls=ttk.Frame(body);controls.pack(fill='x')
        self.search=tk.StringVar();self.availability=tk.StringVar(value='All isolates');self.disease=tk.StringVar(value='All diagnoses')
        ttk.Label(controls,text='Search name, collection ID or accession').grid(row=0,column=0,sticky='w')
        entry=ttk.Entry(controls,textvariable=self.search,font=('Segoe UI',11));entry.grid(row=1,column=0,sticky='ew',padx=(0,12))
        ttk.Label(controls,text='Genome availability').grid(row=0,column=1,sticky='w')
        box=ttk.Combobox(controls,textvariable=self.availability,values=list(LABELS),state='readonly',width=23);box.grid(row=1,column=1,padx=(0,12));box.bind('<<ComboboxSelected>>',lambda _:self.refresh())
        ttk.Label(controls,text='Recorded diagnosis').grid(row=0,column=2,sticky='w')
        diagnoses=sorted({(r['Disease'] or '').strip().lower() for r in collection.rows()}-{''})
        box=ttk.Combobox(controls,textvariable=self.disease,values=['All diagnoses','Not recorded']+diagnoses,state='readonly',width=22);box.grid(row=1,column=2);box.bind('<<ComboboxSelected>>',lambda _:self.refresh())
        ttk.Button(controls,text='Clear filters',command=self.reset).grid(row=1,column=3,padx=(12,0));controls.columnconfigure(0,weight=1)
        self.search.trace_add('write',self.schedule)
        self.status=tk.StringVar();ttk.Label(body,textvariable=self.status).pack(anchor='w',pady=(12,6))
        panes=ttk.Panedwindow(body,orient='vertical');panes.pack(fill='both',expand=True)
        grid=ttk.Frame(panes);panes.add(grid,weight=3)
        cols=['ID','Strain','Genome','Assembly','Length','Diagnosis']
        self.tree=ttk.Treeview(grid,columns=cols,show='headings',selectmode='extended')
        for c,w in zip(cols,[110,140,160,130,105,160]):self.tree.heading(c,text=c);self.tree.column(c,width=w,minwidth=65)
        scroll=ttk.Scrollbar(grid,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set);self.tree.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');self.tree.bind('<<TreeviewSelect>>',self.select)
        detailsframe=ttk.Frame(panes,padding=(0,10,0,0));panes.add(detailsframe,weight=2)
        self.details=tk.Text(detailsframe,height=8,wrap='word',font=('Segoe UI',10),bg='white',relief='flat',padx=12,pady=10,state='disabled')
        dscroll=ttk.Scrollbar(detailsframe,command=self.details.yview);self.details.configure(yscrollcommand=dscroll.set);self.details.pack(side='left',fill='both',expand=True);dscroll.pack(side='right',fill='y')
        actions=ttk.Frame(body);actions.pack(fill='x',pady=(12,0))
        self.view_button=ttk.Button(actions,text='View sequence',command=self.view_sequence);self.view_button.pack(side='left',padx=(0,8))
        self.tree.bind('<Double-1>',lambda _:self.view_sequence() if not self.view_button.instate(['disabled']) else None)
        self.folder_button=ttk.Button(actions,text='Show FASTA file',command=self.show_folder);self.folder_button.pack(side='left')
        self.copy_button=ttk.Button(actions,text='Copy FASTAs…',command=self.copy);self.copy_button.pack(side='left',padx=8)
        ttk.Button(actions,text='Save results as CSV…',command=self.export).pack(side='left')
        ttk.Button(actions,text='How to use',command=self.help).pack(side='right')
        ttk.Label(body,text='Read-only collection. “Raw reads only” means no assembled FASTA is included. Ctrl-click to select several isolates.',foreground='#42566a').pack(anchor='w',pady=(10,0))
        self.refresh();entry.focus_set();window.protocol('WM_DELETE_WINDOW',self.close)
    def schedule(self,*_):
        if self.pending:self.window.after_cancel(self.pending)
        self.pending=self.window.after(180,self.refresh)
    def refresh(self):
        if self.pending:self.window.after_cancel(self.pending);self.pending=None
        self.visible=self.collection.rows(self.search.get(),LABELS[self.availability.get()],self.disease.get())
        self.tree.delete(*self.tree.get_children())
        for r in self.visible:
            available=r['Download_Status']=='downloaded'
            self.tree.insert('','end',iid=r['Strain_ID'],values=(r['Strain_ID'],r['Original_Strain_Name'],'FASTA available' if available else 'Raw reads only' if r['Genome_Availability']=='raw_reads_only' else 'Unavailable',r['Assembly_Level'] or '—',f"{r['Genome_Length_bp']:,}" if r['Genome_Length_bp'] else '—',r['Disease'] or 'Not recorded'))
        self.status.set(f'{len(self.visible)} isolates shown • {sum(r["Download_Status"]=="downloaded" for r in self.visible)} with genome files')
        self.select()
    def reset(self):self.search.set('');self.availability.set('All isolates');self.disease.set('All diagnoses');self.refresh()
    def select(self,*_):
        selected=self.tree.selection();self.folder_button.state(['!disabled'] if len(selected)==1 and any(g['Download_Status']=='downloaded' for g in self.collection.genomes(selected[0])) else ['disabled'])
        self.view_button.state(['disabled'] if self.folder_button.instate(['disabled']) else ['!disabled'])
        self.copy_button.state(['!disabled'] if any(g['Download_Status']=='downloaded' for sid in selected for g in self.collection.genomes(sid)) else ['disabled'])
        text='Select an isolate to see its accessions, genome files, sequencing runs and source evidence.'
        if selected:
            r=next(r for r in self.visible if r['Strain_ID']==selected[0]);lines=[f"{r['Original_Strain_Name']} — {r['Strain_ID']}",f"BioSample: {r['BioSample_ID']}   |   Country: {r['Country']}   |   Collection year: {r['Collection_Year'] or 'Not recorded'}"]
            for g in self.collection.genomes(selected[0]):lines.extend([f"Assembly: {g['Genome_ID']}  |  {g['Assembly_Level']}",f"Genome file: {g['Genome_File'] or 'Not available'}"])
            runs=self.collection.runs(selected[0]);lines.append('External run accessions (raw read files are NOT included): '+(', '.join(r['SRA_Accession'] for r in runs) or 'None recorded'))
            if not self.collection.genomes(selected[0]):lines.append('No assembled genome is included. Raw sequencing reads have not been downloaded.')
            lines.append('\nSources:')
            for ref in self.collection.references(selected[0]):lines.append(ref['Title']+'\n'+ref['URL'])
            if len(selected)>1:lines.insert(0,f'{len(selected)} isolates selected. Details below are for the first selected isolate.\n')
            text='\n'.join(lines)
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',text);self.details.configure(state='disabled')
    def selected_path(self):
        selected=self.tree.selection()
        if len(selected)!=1:raise ValueError('Select one isolate with a genome file.')
        genomes=[g for g in self.collection.genomes(selected[0]) if g['Download_Status']=='downloaded']
        if not genomes:raise ValueError('No genome file is included for this isolate.')
        return self.collection.path(genomes[0])
    def view_sequence(self):
        try:
            p=self.selected_path()
            with p.open(encoding='ascii') as f:preview=f.read(100001)
            top=tk.Toplevel(self.window);top.title('Genome sequence — '+p.name);top.geometry('950x600')
            frame=ttk.Frame(top,padding=16);frame.pack(fill='both',expand=True)
            ttk.Label(frame,text=p.name,font=('Segoe UI',12,'bold')).pack(anchor='w')
            pathbox=ttk.Entry(frame);pathbox.insert(0,str(p));pathbox.configure(state='readonly');pathbox.pack(fill='x',pady=8)
            note='Read-only preview: first 100,000 characters. Copy the FASTA file to use the full genome.' if len(preview)>100000 else 'Read-only preview of the complete FASTA file.'
            ttk.Label(frame,text=note,wraplength=850).pack(anchor='w',pady=(0,8))
            area=ttk.Frame(frame);area.pack(fill='both',expand=True)
            text=tk.Text(area,wrap='none',font=('Consolas',10));text.insert('1.0',preview[:100000]);text.configure(state='disabled')
            vertical=ttk.Scrollbar(area,command=text.yview);horizontal=ttk.Scrollbar(area,orient='horizontal',command=text.xview)
            text.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
            text.grid(row=0,column=0,sticky='nsew');vertical.grid(row=0,column=1,sticky='ns');horizontal.grid(row=1,column=0,sticky='ew');area.rowconfigure(0,weight=1);area.columnconfigure(0,weight=1)
            actions=ttk.Frame(frame);actions.pack(fill='x',pady=(10,0))
            ttk.Button(actions,text='Show this FASTA file',command=lambda:self.reveal_path(p)).pack(side='left')
            def copy_path():top.clipboard_clear();top.clipboard_append(str(p))
            ttk.Button(actions,text='Copy file path',command=copy_path).pack(side='left',padx=8)
            ttk.Button(actions,text='Close',command=top.destroy).pack(side='right')
            return top,text
        except Exception as e:messagebox.showerror('Cannot view genome',str(e),parent=self.window)
    def reveal_path(self,p):
        if os.name=='nt':subprocess.Popen(['explorer.exe','/select,',str(p)])
        else:webbrowser.open(p.parent.as_uri())
    def show_folder(self):
        try:
            self.reveal_path(self.selected_path())
        except Exception as e:messagebox.showerror('Cannot open genome folder',str(e),parent=self.window)
    def copy(self):
        dest=filedialog.askdirectory(title='Choose where to copy the selected genome files',parent=self.window)
        if not dest:return
        try:
            n=self.collection.copy_genomes(self.tree.selection(),dest);messagebox.showinfo('Genomes copied',f'{n} FASTA files are ready in:\n{dest}\n\nFiles were checked against their recorded checksums.',parent=self.window)
        except Exception as e:messagebox.showerror('Copy not completed',str(e),parent=self.window)
    def export(self):
        if not self.visible:messagebox.showinfo('No results','Clear or change your filters first.',parent=self.window);return
        path=filedialog.asksaveasfilename(title='Save the currently displayed results',defaultextension='.csv',filetypes=[('Spreadsheet CSV','*.csv')],initialfile='IranHpDB_results.csv',parent=self.window)
        if path:
            try:export_rows(path,self.visible);messagebox.showinfo('Results saved',f'{len(self.visible)} rows saved. Open the CSV in Excel or another spreadsheet program.',parent=self.window)
            except Exception as e:messagebox.showerror('Could not save results',str(e),parent=self.window)
    def help(self):messagebox.showinfo('Using IranHpDB','1. Search by strain name or accession, or choose a filter.\n2. Select a row and click View sequence for a read-only DNA preview.\n3. Show FASTA file locates the exact file. Copy FASTAs saves complete files to a folder you choose.\n4. Save results as CSV saves the visible list for Excel.\n\nRaw sequencing files are not included. Run accessions are external references only.\n\nKeep the Collection folder beside the launcher. English and Persian quick guides are beside it. MySQL is optional.\n\nThe collection is provisional; some public sources are still unresolved.',parent=self.window)
    def close(self):self.collection.db.close();self.window.destroy()

def main():
    window=tk.Tk();window.withdraw()
    try:c=Collection();Browser(window,c);window.deiconify();window.mainloop()
    except Exception as e:messagebox.showerror('IranHpDB could not open',str(e)+'\n\nKeep the complete IranHpDB folder together, including Database and Genomes.',parent=window);window.destroy()

def self_test(output):
    """Exercise the actual bundled widgets and data with no installed Python."""
    import json,tempfile
    window=tk.Tk();window.withdraw();collection=Collection();app=Browser(window,collection)
    try:
        window.update_idletasks()
        assert len(app.tree.get_children())==320
        app.availability.set('Genome available');app.refresh()
        assert len(app.tree.get_children())==211
        sid=app.tree.get_children()[0];app.tree.selection_set(sid);app.select()
        assert not app.copy_button.instate(['disabled'])
        assert not app.view_button.instate(['disabled'])
        assert '267' not in app.overview.cget('text')
        assert 'runs' not in app.overview.cget('text')
        preview,sequence=app.view_sequence();preview.withdraw()
        assert sequence.get('1.0','end').startswith('>')
        assert sequence.cget('state')=='disabled'
        assert app.selected_path().is_file()
        preview.destroy()
        assert 'Genome file:' in app.details.get('1.0','end')
        with tempfile.TemporaryDirectory(dir=Path(output).parent) as folder:
            assert collection.copy_genomes([sid],folder)==1
            export_rows(Path(folder)/'results.csv',app.visible)
            with (Path(folder)/'results.csv').open(encoding='utf-8-sig') as f:assert len(list(csv.DictReader(f)))==211
        app.availability.set('Raw reads only');app.refresh()
        assert len(app.tree.get_children())==109
        app.tree.selection_set(app.tree.get_children()[0]);app.select()
        assert app.copy_button.instate(['disabled'])
        assert app.view_button.instate(['disabled'])
        assert app.folder_button.instate(['disabled'])
        app.search.set('no-such-isolate-123456789');app.refresh();assert not app.tree.get_children()
        app.reset();assert len(app.tree.get_children())==320
        try:collection.db.execute('DELETE FROM Strains')
        except sqlite3.OperationalError:pass
        else:raise AssertionError('Database must be read-only')
        Path(output).write_text(json.dumps(dict(status='passed',frozen=bool(getattr(sys,'frozen',False)),root=str(ROOT),counts=collection.counts(),checks=['widgets','filters','selection','details','sequence_preview','exact_file_path','no_run_count_on_home','copy_checksums','csv_export','read_only','reset']),indent=2),encoding='utf8')
    finally:app.close()

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--self-test':self_test(sys.argv[2])
    else:main()
