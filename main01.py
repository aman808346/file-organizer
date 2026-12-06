import os
import shutil
import hashlib
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path

CATEGORIES = {
    'Images': '.jpg .jpeg .png .gif .webp .bmp .heic',
    'Documents': '.pdf .doc .docx .txt .ppt .pptx .xls .xlsx .csv',
    'Videos': '.mp4 .mkv .avi .mov',
    'Audio': '.mp3 .wav .aac .flac',
    'Archives': '.zip .rar .7z',
    'Programs': '.py .java .cpp .html .css .js'
}

def category(path):
    return next((name for name, extensions in CATEGORIES.items()
                 if path.suffix.lower() in extensions.split()), 'Others')

def organize(folder, log):
    count = 0
    for source in list(folder.iterdir()):
        if not source.is_file() or source.is_symlink() or source.resolve() == Path(__file__).resolve():
            continue
        target = folder / category(source)
        try:
            if target.is_symlink() or (hasattr(target, 'is_junction') and target.is_junction()):
                raise OSError('Linked destination skipped')
            target.mkdir(exist_ok=True)
            dest = target / source.name
            i = 1
            while os.path.lexists(dest):
                dest = target / f'{source.stem}_{i}{source.suffix}'
                i += 1
            shutil.move(str(source), str(dest))
            log(f'{source.name} -> {target.name}')
            count += 1
        except OSError as error:
            log(f'Skipped: {source.name}: {error}')
    return count

def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda: file.read(65536), b''):
            digest.update(block)
    return digest.hexdigest()

def duplicates(folder, log):
    seen = {}
    count = 0
    for directory, dirs, files in os.walk(folder, onerror=lambda e: log(str(e))):
        dirs[:] = sorted(d for d in dirs if not (Path(directory)/d).is_symlink() and not (hasattr(Path(directory)/d, 'is_junction') and (Path(directory)/d).is_junction()))
        for name in sorted(files):
            path = Path(directory) / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                key = (path.stat().st_size, file_hash(path))
                if key in seen:
                    count += 1
                    log(f'Duplicate: {path.relative_to(folder)}\nFirst match: {seen[key].relative_to(folder)}\n')
                else:
                    seen[key] = path
            except OSError as error:
                log(f'Skipped: {path}: {error}')
    return count

def main():
    root = tk.Tk()
    root.title('Smart File Manager')
    root.geometry('960x680')
    root.minsize(700, 550)
    bg = '#152238'
    root.configure(bg=bg)
    selected = tk.StringVar()
    moved = tk.StringVar(value='0')
    found = tk.StringVar(value='0')
    status = tk.StringVar(value='Ready - select a folder to begin')
    def browse():
        folder = filedialog.askdirectory()
        if folder:
            selected.set(folder)
            clear()
    def clear():
        output.delete('1.0', tk.END)
        moved.set('0')
        found.set('0')
        status.set('Ready')
    def log(text):
        output.insert(tk.END, text + '\n')
        output.see(tk.END)
    def run(mode):
        if not selected.get() or not Path(selected.get()).is_dir():
            messagebox.showwarning('Select folder', 'Please browse and select a folder first.')
            return
        folder = Path(selected.get())
        if mode == 'organize' and not messagebox.askyesno('Confirm', f'Move files into category folders inside:\n{folder}\n\nContinue?'):
            return
        output.delete('1.0', tk.END)
        status.set('Working...')
        root.update_idletasks()
        try:
            if mode == 'organize':
                n = organize(folder, log)
                moved.set(str(n))
                result = f'{n} files organized.'
            else:
                n = duplicates(folder, log)
                found.set(str(n))
                result = f'{n} duplicate files found. No files deleted.'
            log('\n' + result)
            status.set(result)
            messagebox.showinfo('Completed', result)
        except OSError as error:
            status.set('Operation failed')
            messagebox.showerror('Error', str(error))
    def button(parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg='white', activeforeground='white', activebackground=color, relief='flat', font=('Segoe UI', 11, 'bold'), cursor='hand2', padx=15, pady=10)
    tk.Label(root, text='SMART FILE MANAGER', font=('Segoe UI', 26, 'bold'), bg=bg, fg='white').pack(pady=(20, 3))
    tk.Label(root, text='File Organizer & Duplicate Files Finder', font=('Segoe UI', 12), bg=bg, fg='#CBD5E1').pack()
    row = tk.Frame(root, bg=bg)
    row.pack(fill='x', padx=25, pady=20)
    tk.Entry(row, textvariable=selected, font=('Segoe UI', 11), state='readonly', readonlybackground='white').pack(side='left', fill='x', expand=True, ipady=10)
    button(row, 'Browse Folder', browse, '#2563EB').pack(side='left', padx=(10,0))
    row = tk.Frame(root, bg=bg)
    row.pack(fill='x', padx=25)
    button(row, 'Organize Files', lambda: run('organize'), '#059669').pack(side='left', expand=True, fill='x', padx=(0,5))
    button(row, 'Find Duplicates', lambda: run('duplicates'), '#2563EB').pack(side='left', expand=True, fill='x', padx=5)
    button(row, 'Clear Results', clear, '#475569').pack(side='left', padx=(5,0))
    row = tk.Frame(root, bg=bg)
    row.pack(fill='x', padx=25, pady=15)
    for title, value in [('Organized Files', moved), ('Duplicate Files', found)]:
        card = tk.Frame(row, bg='#24354D')
        card.pack(side='left', expand=True, fill='x', padx=5)
        tk.Label(card, text=title, bg='#24354D', fg='white', font=('Segoe UI', 11)).pack(pady=(8,0))
        tk.Label(card, textvariable=value, bg='#24354D', fg='#60A5FA', font=('Segoe UI', 24, 'bold')).pack(pady=(0,8))
    tk.Label(root, text='ACTIVITY LOG', bg=bg, fg='white', font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=25)
    output = scrolledtext.ScrolledText(root, bg='#0C1525', fg='#86EFAC', font=('Consolas', 11), wrap=tk.WORD)
    output.pack(fill='both', expand=True, padx=25, pady=8)
    tk.Label(root, textvariable=status, bg=bg, fg='#CBD5E1', font=('Segoe UI', 10)).pack(pady=(0,12))
    root.mainloop()

if __name__ == '__main__':
    main()
