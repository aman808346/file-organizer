import os, shutil, hashlib, ctypes
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

def linked(p):
    return p.is_symlink() or getattr(p, 'is_junction', lambda: False)() or bool(getattr(p.lstat(), 'st_file_attributes', 0) & 1024)

def category(p):
    ext = p.suffix.lower().lstrip('.')
    return {'jpeg':'JPG','doc':'Word','docx':'Word','xls':'Excel','xlsx':'Excel','ppt':'PowerPoint','pptx':'PowerPoint','py':'Python'}.get(ext, 'Format_'+ext.upper() if ext.upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} else ext.upper() or 'No_Extension')

def organize(folder, log):
    count=0
    for p in list(folder.iterdir()):
        try:
            if linked(p) or not p.is_file() or p.resolve()==Path(__file__).resolve(): continue
            target=folder/category(p)
            if os.path.lexists(target) and linked(target): raise OSError('Linked folder skipped')
            target.mkdir(exist_ok=True)
            dest=target/p.name
            i=1
            while os.path.lexists(dest):
                dest=target/f'{p.stem}_{i}{p.suffix}'; i+=1
            shutil.move(str(p),str(dest)); count+=1; log(f'{p.name} -> {target.name}')
        except OSError as e: log(str(e))
    return count

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def scan(folder, log):
    seen={}; rows=[]
    for directory, dirs, files in os.walk(folder, onerror=lambda e:log(str(e))):
        dirs[:]=[d for d in sorted(dirs) if not linked(Path(directory)/d)]
        for name in sorted(files):
            p=Path(directory)/name
            try:
                if linked(p) or not p.is_file() or p.resolve()==Path(__file__).resolve(): continue
                size=p.stat().st_size; key=(size,digest(p))
                if key in seen: rows.append((p,seen[key],size,key[1]))
                else: seen[key]=p
            except OSError as e: log(str(e))
    return rows

def recycle(p):
    if os.name!='nt': raise OSError('Recycle Bin requires Windows')
    from ctypes import wintypes
    class Operation(ctypes.Structure):
        _fields_=[('hwnd',wintypes.HWND),('wFunc',wintypes.UINT),('pFrom',wintypes.LPCWSTR),('pTo',wintypes.LPCWSTR),('fFlags',wintypes.WORD),('aborted',wintypes.BOOL),('mappings',ctypes.c_void_p),('title',wintypes.LPCWSTR)]
    op=Operation(); op.wFunc=3; op.pFrom=str(p)+'\0\0'; op.fFlags=0x40|0x10|0x400
    result=ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if result or op.aborted or p.exists(): raise OSError('Recycle operation failed or cancelled')

def launch():
    root=tk.Tk(); root.title('Smart File Manager'); root.geometry('1050x700'); root.minsize(800,550); root.configure(bg='#152238')
    path=tk.StringVar(); status=tk.StringVar(value='Select a test folder to begin'); records={}
    def label(text,size=12):
        tk.Label(root,text=text,bg='#152238',fg='white',font=('Segoe UI',size,'bold')).pack(pady=8)
    label('SMART FILE MANAGER',25); label('Format-wise Organizer | Duplicate Files Finder')
    bar=tk.Frame(root,bg='#152238'); bar.pack(fill='x',padx=24,pady=10)
    tk.Entry(bar,textvariable=path,state='readonly',font=('Segoe UI',12)).pack(side='left',fill='x',expand=True,ipady=8)
    def button(parent,text,cmd,color):
        tk.Button(parent,text=text,command=cmd,bg=color,fg='white',font=('Segoe UI',11,'bold'),relief='flat',cursor='hand2').pack(side='left',padx=5,ipady=7)
    def clear():
        records.clear(); tree.delete(*tree.get_children()); output.delete('1.0','end')
    def browse():
        p=filedialog.askdirectory()
        if p: path.set(p); clear(); status.set('Folder selected')
    button(bar,'Browse Folder',browse,'#2563eb')
    def folder():
        if not path.get() or not Path(path.get()).is_dir(): messagebox.showwarning('Folder','Select a valid folder first'); return None
        return Path(path.get()).resolve()
    def log(s): output.insert('end',s+'\n'); output.see('end')
    def run_org():
        p=folder()
        if p is None or not messagebox.askyesno('Confirm','Move top-level files into format folders? Use a backup or test folder.'): return
        clear(); n=organize(p,log); status.set(f'Organized files: {n}'); messagebox.showinfo('Done',f'{n} files organized')
    def run_scan():
        p=folder()
        if p is None:return
        clear()
        try:
            for i,row in enumerate(scan(p,log)):
                records[str(i)]=row; a,b,size,h=row
                tree.insert('', 'end',iid=str(i),values=(str(a.relative_to(p)),str(b.relative_to(p)),f'{size:,}'))
            status.set(f'Duplicate files: {len(records)} | Select rows to remove')
        except OSError as e: log(str(e))
    def remove(all_rows=False):
        ids=list(records) if all_rows else list(tree.selection())
        if not ids: messagebox.showinfo('Select','Select duplicate rows first'); return
        if not messagebox.askyesno('Confirm removal',f'Send {len(ids)} duplicate file(s) to Recycle Bin? First matching copies will be retained. Windows may permanently remove files on locations without recycle support. Continue only with backed-up local files.'):return
        n=0
        for i in ids:
            a,b,size,h=records[i]
            try:
                if linked(a) or linked(b) or any(linked(q) for q in a.parents if q.exists()) or any(linked(q) for q in b.parents if q.exists()) or a.samefile(b) or digest(a)!=h or digest(b)!=h: raise OSError('Files changed or linked; skipped')
                recycle(a); n+=1; log(f'Removed: {a}'); tree.delete(i); del records[i]
            except OSError as e: log(f'Skipped {a}: {e}')
        status.set(f'Removed: {n} | Remaining duplicates: {len(records)}')
    actions=tk.Frame(root,bg='#152238'); actions.pack(pady=8)
    button(actions,'Organize Files',run_org,'#059669'); button(actions,'Find Duplicates',run_scan,'#2563eb'); button(actions,'Delete Selected',lambda:remove(),'#b45309'); button(actions,'Delete All Duplicates',lambda:remove(True),'#b91c1c')
    tk.Label(root,textvariable=status,bg='#24354d',fg='white',font=('Segoe UI',12)).pack(fill='x',padx=24,pady=10,ipady=8)
    panel=tk.Frame(root); panel.pack(fill='both',expand=True,padx=24)
    tree=ttk.Treeview(panel,columns=('duplicate','keep','size'),show='headings',selectmode='extended')
    for col,title,width in [('duplicate','Duplicate file (remove)',360),('keep','Matching file (keep)',360),('size','Bytes',100)]: tree.heading(col,text=title); tree.column(col,width=width)
    scroll=ttk.Scrollbar(panel,orient='vertical',command=tree.yview); tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); tree.pack(fill='both',expand=True)
    output=tk.Text(root,height=7,bg='#0c1525',fg='#86efac',font=('Consolas',10)); output.pack(fill='x',padx=24,pady=12)
    root.mainloop()

if __name__=='__main__': launch()
