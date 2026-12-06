
import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

def browse_folder():
    folder = filedialog.askdirectory()
    if folder:
        folder_path.set(folder)

def organize_files():
    folder = folder_path.get()

    if not os.path.isdir(folder):
        messagebox.showwarning("Warning", "Select a folder first!")
        return

    categories = {
        "Images": [".jpg", ".jpeg", ".png", ".gif"],
        "Documents": [".pdf", ".docx", ".txt", ".pptx", ".xlsx"],
        "Videos": [".mp4", ".mkv", ".avi"],
        "Audio": [".mp3", ".wav"],
        "Archives": [".zip", ".rar"],
        "Programs": [".py", ".java", ".cpp", ".html"]
    }

    output.delete("1.0", tk.END)
    count = 0

    for filename in os.listdir(folder):
        source = os.path.join(folder, filename)

        if not os.path.isfile(source) or os.path.islink(source):
            continue

        if os.path.abspath(source) == os.path.abspath(__file__):
            continue

        extension = os.path.splitext(filename)[1].lower()
        category = "Others"

        for name, extensions in categories.items():
            if extension in extensions:
                category = name
                break

        target = os.path.join(folder, category)

        try:
            os.makedirs(target, exist_ok=True)
            destination = os.path.join(target, filename)

            if os.path.exists(destination):
                output.insert(tk.END, f"Skipped: {filename}\n")
                continue

            shutil.move(source, destination)
            output.insert(tk.END, f"{filename} -> {category}\n")
            count += 1

        except OSError as error:
            output.insert(tk.END, f"Error: {error}\n")

    output.insert(tk.END, f"\nTotal organized files: {count}")
    messagebox.showinfo("Success", f"{count} files organized!")

root = tk.Tk()
root.title("Smart File Manager")
root.geometry("850x600")
root.configure(bg="#152238")

folder_path = tk.StringVar()

tk.Label(
    root, text="SMART FILE MANAGER",
    font=("Arial", 25, "bold"),
    bg="#152238", fg="white"
).pack(pady=25)

tk.Label(
    root, text="File Organizer and Duplicate Files Finder",
    font=("Arial", 13),
    bg="#152238", fg="white"
).pack()

frame = tk.Frame(root, bg="#152238")
frame.pack(fill="x", padx=30, pady=25)

tk.Entry(
    frame, textvariable=folder_path,
    font=("Arial", 12)
).pack(side="left", fill="x", expand=True, ipady=10)

tk.Button(
    frame, text="Browse Folder",
    command=browse_folder,
    bg="#2563EB", fg="white",
    font=("Arial", 11, "bold")
).pack(side="left", padx=10, ipady=7)

tk.Button(
    root, text="Organize Files",
    command=organize_files,
    bg="#059669", fg="white",
    font=("Arial", 14, "bold"),
    cursor="hand2"
).pack(fill="x", padx=30, ipady=12)

output = tk.Text(
    root, bg="#0C1525", fg="#86EFAC",
    font=("Consolas", 12)
)
output.pack(fill="both", expand=True, padx=30, pady=25)

root.mainloop()
