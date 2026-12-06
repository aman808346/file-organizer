
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from collections import defaultdict
from send2trash import send2trash
import hashlib
import shutil

# ================= THEME SETTINGS =================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ================= FILE CATEGORIES =================

CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif",
               ".webp", ".bmp", ".svg", ".heic"],
    "PDF": [".pdf"],
    "Documents": [".doc", ".docx", ".txt",
                  ".rtf", ".odt"],
    "Videos": [".mp4", ".mkv", ".avi",
               ".mov", ".wmv"],
    "Audio": [".mp3", ".wav", ".aac",
              ".flac", ".m4a"],
    "Excel": [".xlsx", ".xls", ".csv"],
    "Presentations": [".ppt", ".pptx"],
    "Archives": [".zip", ".rar", ".7z", ".tar"],
    "Programs": [".py", ".java", ".cpp", ".c",
                 ".html", ".css", ".js"],
    "Applications": [".exe", ".msi"]
}


class FileFlow(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("FileFlow - Smart File Manager")
        self.geometry("1150x800")
        self.minsize(900, 700)
        self.configure(fg_color="#0F172A")

        self.folder_path = ""
        self.duplicate_items = []

        self.create_ui()

    # ================= USER INTERFACE =================

    def create_ui(self):

        # Header
        header = ctk.CTkFrame(
            self, fg_color="#111827",
            corner_radius=15
        )
        header.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(
            header,
            text="📁 FileFlow",
            font=("Segoe UI", 34, "bold"),
            text_color="#38BDF8"
        ).pack(anchor="w", padx=25, pady=(15, 0))

        ctk.CTkLabel(
            header,
            text="SMART FILE ORGANIZER & DUPLICATE FINDER",
            font=("Segoe UI", 13),
            text_color="#94A3B8"
        ).pack(anchor="w", padx=27, pady=(0, 15))

        # Dashboard
        dashboard = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        dashboard.pack(fill="x", padx=20, pady=5)

        for i in range(3):
            dashboard.grid_columnconfigure(i, weight=1)

        self.total_label = self.create_card(
            dashboard, "TOTAL FILES",
            "0", "#38BDF8", 0
        )

        self.organized_label = self.create_card(
            dashboard, "ORGANIZED FILES",
            "0", "#34D399", 1
        )

        self.duplicate_label = self.create_card(
            dashboard, "DUPLICATE COPIES",
            "0", "#FB923C", 2
        )

        # Folder selection
        folder_frame = ctk.CTkFrame(
            self, fg_color="#1E293B",
            corner_radius=12
        )
        folder_frame.pack(fill="x", padx=20, pady=12)

        self.path_entry = ctk.CTkEntry(
            folder_frame,
            placeholder_text="Select a folder to get started...",
            height=45,
            font=("Segoe UI", 14),
            fg_color="#0F172A",
            border_color="#334155"
        )
        self.path_entry.pack(
            side="left", fill="x",
            expand=True, padx=12, pady=12
        )

        self.path_entry.configure(state="readonly")

        ctk.CTkButton(
            folder_frame,
            text="📂 Browse Folder",
            command=self.select_folder,
            height=45,
            width=170,
            font=("Segoe UI", 14, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8"
        ).pack(side="right", padx=12)

        # Action buttons
        actions = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        actions.pack(fill="x", padx=20, pady=5)

        for i in range(4):
            actions.grid_columnconfigure(i, weight=1)

        buttons = [
            ("📁 Organize Files",
             self.organize_files, "#059669", "#047857"),

            ("🔍 Find Duplicates",
             self.find_duplicates, "#2563EB", "#1D4ED8"),

            ("✓ Select All Copies",
             self.select_all, "#7C3AED", "#6D28D9"),

            ("🗑 Delete Selected",
             self.delete_selected, "#DC2626", "#B91C1C")
        ]

        for i, (text, command, color, hover) in enumerate(buttons):
            ctk.CTkButton(
                actions,
                text=text,
                command=command,
                height=48,
                corner_radius=10,
                font=("Segoe UI", 13, "bold"),
                fg_color=color,
                hover_color=hover
            ).grid(
                row=0, column=i,
                sticky="ew", padx=4
            )

        # Results section
        result_frame = ctk.CTkFrame(
            self, fg_color="#1E293B",
            corner_radius=15
        )
        result_frame.pack(
            fill="both", expand=True,
            padx=20, pady=15
        )

        ctk.CTkLabel(
            result_frame,
            text="Duplicate File Results",
            font=("Segoe UI", 21, "bold"),
            text_color="#F8FAFC"
        ).pack(anchor="w", padx=18, pady=(15, 0))

        ctk.CTkLabel(
            result_frame,
            text="Select the duplicate copies you want to remove.",
            font=("Segoe UI", 12),
            text_color="#94A3B8"
        ).pack(anchor="w", padx=18, pady=(0, 10))

        self.results = ctk.CTkScrollableFrame(
            result_frame,
            fg_color="#0F172A",
            corner_radius=10
        )
        self.results.pack(
            fill="both", expand=True,
            padx=12, pady=(0, 12)
        )

        ctk.CTkLabel(
            self.results,
            text="No results yet.\nSelect a folder and scan for duplicates.",
            font=("Segoe UI", 15),
            text_color="#64748B"
        ).pack(pady=45)

        # Progress bar
        self.progress = ctk.CTkProgressBar(
            self,
            progress_color="#38BDF8",
            fg_color="#334155",
            height=7
        )
        self.progress.pack(fill="x", padx=25, pady=5)
        self.progress.set(0)

        # Footer
        footer = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        footer.pack(fill="x", padx=25, pady=(0, 10))

        self.status = ctk.CTkLabel(
            footer,
            text="● System Ready",
            text_color="#34D399",
            font=("Segoe UI", 12)
        )
        self.status.pack(side="left")

        ctk.CTkLabel(
            footer,
            text="FileFlow v1.0 | Python Desktop Application",
            text_color="#64748B",
            font=("Segoe UI", 11)
        ).pack(side="right")

    # ================= DASHBOARD CARD =================

    def create_card(self, parent, title, value, color, col):

        card = ctk.CTkFrame(
            parent,
            fg_color="#1E293B",
            corner_radius=15,
            border_width=1,
            border_color="#334155"
        )
        card.grid(
            row=0, column=col,
            sticky="nsew", padx=5
        )

        ctk.CTkLabel(
            card,
            text=title,
            font=("Segoe UI", 12, "bold"),
            text_color="#94A3B8"
        ).pack(anchor="w", padx=20, pady=(15, 0))

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Segoe UI", 36, "bold"),
            text_color=color
        )
        value_label.pack(
            anchor="w", padx=20, pady=(0, 15)
        )

        return value_label

    # ================= SELECT FOLDER =================

    def select_folder(self):

        folder = filedialog.askdirectory()

        if folder:
            self.folder_path = folder

            self.path_entry.configure(state="normal")
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, folder)
            self.path_entry.configure(state="readonly")

            self.clear_results()
            self.organized_label.configure(text="0")
            self.duplicate_label.configure(text="0")
            self.progress.set(0)

            self.update_file_count()
            self.status.configure(text="● Folder selected")

    def check_folder(self):

        if not self.folder_path:
            messagebox.showwarning(
                "Folder Required",
                "Please select a folder first."
            )
            return False

        if not Path(self.folder_path).is_dir():
            messagebox.showerror(
                "Error", "Selected folder does not exist."
            )
            return False

        return True

    def get_files(self):

        files = []

        for file in Path(self.folder_path).rglob("*"):
            if file.is_file() and not file.is_symlink():
                files.append(file)

        return files

    def update_file_count(self):

        if self.folder_path:
            total = len(self.get_files())
            self.total_label.configure(text=str(total))

    # ================= FILE ORGANIZER =================

    def get_category(self, extension):

        for category, extensions in CATEGORIES.items():
            if extension.lower() in extensions:
                return category

        return "Others"

    def organize_files(self):

        if not self.check_folder():
            return

        folder = Path(self.folder_path)

        files = [
            file for file in folder.iterdir()
            if file.is_file() and not file.is_symlink()
        ]

        if not files:
            messagebox.showinfo(
                "Information",
                "No unorganized files found in this folder."
            )
            return

        confirm = messagebox.askyesno(
            "Organize Files",
            f"Organize {len(files)} files into category folders?"
        )

        if not confirm:
            return

        self.clear_results()
        self.duplicate_label.configure(text="0")

        count = 0
        errors = 0

        self.status.configure(text="● Organizing files...")
        self.update_idletasks()

        for index, file in enumerate(files):

            try:
                category = self.get_category(file.suffix)
                destination_folder = folder / category

                if destination_folder.is_symlink():
                    raise OSError("Unsafe destination folder")

                destination_folder.mkdir(exist_ok=True)

                destination = destination_folder / file.name

                # Prevent overwriting existing files
                number = 1

                while destination.exists():
                    destination = destination_folder / (
                        f"{file.stem}_{number}{file.suffix}"
                    )
                    number += 1

                shutil.move(str(file), str(destination))
                count += 1

            except OSError:
                errors += 1

            self.progress.set((index + 1) / len(files))
            self.update_idletasks()

        self.organized_label.configure(text=str(count))
        self.update_file_count()

        self.status.configure(
            text=f"● {count} files organized successfully"
        )

        messagebox.showinfo(
            "Organization Complete",
            f"Organized: {count} files\n"
            f"Failed: {errors} files"
        )

    # ================= SHA-256 HASHING =================

    def calculate_hash(self, file_path):

        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:

            while True:
                block = file.read(65536)

                if not block:
                    break

                sha256.update(block)

        return sha256.hexdigest()

    # ================= FIND DUPLICATES =================

    def find_duplicates(self, show_message=True):

        if not self.check_folder():
            return

        self.clear_results()

        files = self.get_files()

        size_groups = defaultdict(list)
        hash_groups = defaultdict(list)

        self.status.configure(
            text="● Scanning files for duplicates..."
        )
        self.progress.set(0)
        self.update_idletasks()

        skipped = 0

        # Group files by size for faster scanning
        for file in files:
            try:
                size_groups[file.stat().st_size].append(file)
            except OSError:
                skipped += 1

        candidates = [
            file
            for group in size_groups.values()
            if len(group) > 1
            for file in group
        ]

        # Compare actual file contents
        for index, file in enumerate(candidates):

            try:
                file_hash = self.calculate_hash(file)
                hash_groups[file_hash].append(file)

            except OSError:
                skipped += 1

            self.progress.set(
                (index + 1) / len(candidates)
            )
            self.update_idletasks()

        duplicate_count = 0
        group_number = 1
        wasted_space = 0

        for file_hash, group in hash_groups.items():

            if len(group) > 1:

                group.sort(
                    key=lambda p: (
                        len(p.name), str(p).lower()
                    )
                )

                original = group[0]

                ctk.CTkLabel(
                    self.results,
                    text=f"DUPLICATE GROUP {group_number}",
                    font=("Segoe UI", 13, "bold"),
                    text_color="#38BDF8"
                ).pack(anchor="w", padx=12, pady=(12, 5))

                self.add_file_row(
                    original, True, original, file_hash
                )

                for duplicate in group[1:]:

                    self.add_file_row(
                        duplicate, False, original, file_hash
                    )

                    duplicate_count += 1

                    try:
                        wasted_space += duplicate.stat().st_size
                    except OSError:
                        pass

                group_number += 1

        self.duplicate_label.configure(
            text=str(duplicate_count)
        )

        self.total_label.configure(text=str(len(files)))
        self.progress.set(1)

        if duplicate_count == 0:

            ctk.CTkLabel(
                self.results,
                text="✓ No duplicate files detected.",
                font=("Segoe UI", 19, "bold"),
                text_color="#34D399"
            ).pack(pady=45)

        self.status.configure(
            text=f"● Scan complete | "
                 f"{duplicate_count} duplicate copies | "
                 f"{skipped} skipped"
        )

        if show_message:
            messagebox.showinfo(
                "Scan Complete",
                f"Duplicate copies: {duplicate_count}\n"
                f"Recoverable space: "
                f"{self.format_size(wasted_space)}\n"
                f"Skipped files: {skipped}"
            )

    # ================= DUPLICATE FILE ROW =================

    def add_file_row(
        self, file, is_original, original, file_hash
    ):

        row = ctk.CTkFrame(
            self.results,
            fg_color="#1E293B",
            corner_radius=8
        )
        row.pack(fill="x", padx=5, pady=3)

        variable = ctk.BooleanVar(value=False)

        checkbox = ctk.CTkCheckBox(
            row,
            text="",
            variable=variable,
            width=25,
            checkbox_width=20,
            checkbox_height=20,
            fg_color="#2563EB"
        )
        checkbox.pack(side="left", padx=12, pady=12)

        if is_original:
            checkbox.configure(state="disabled")

        details = ctk.CTkFrame(
            row, fg_color="transparent"
        )
        details.pack(
            side="left", fill="x",
            expand=True, pady=6
        )

        ctk.CTkLabel(
            details,
            text=file.name,
            font=("Segoe UI", 14, "bold"),
            text_color="#F8FAFC"
        ).pack(anchor="w")

        ctk.CTkLabel(
            details,
            text=str(file),
            font=("Segoe UI", 10),
            text_color="#94A3B8",
            wraplength=450,
            justify="left"
        ).pack(anchor="w")

        try:
            size = self.format_size(file.stat().st_size)
        except OSError:
            size = "Unavailable"

        ctk.CTkLabel(
            row,
            text=size,
            font=("Segoe UI", 12),
            text_color="#CBD5E1"
        ).pack(side="right", padx=12)

        ctk.CTkLabel(
            row,
            text="KEEP" if is_original else "DUPLICATE",
            text_color=(
                "#34D399" if is_original else "#FB923C"
            ),
            font=("Segoe UI", 11, "bold")
        ).pack(side="right", padx=10)

        if not is_original:

            self.duplicate_items.append({
                "path": file,
                "variable": variable,
                "original": original,
                "hash": file_hash
            })

    # ================= SELECT ALL =================

    def select_all(self):

        if not self.duplicate_items:
            messagebox.showinfo(
                "Information",
                "Scan for duplicate files first."
            )
            return

        for item in self.duplicate_items:
            item["variable"].set(True)

        self.status.configure(
            text="● All duplicate copies selected"
        )

    # ================= DELETE SELECTED =================

    def delete_selected(self):

        selected = [
            item for item in self.duplicate_items
            if item["variable"].get()
        ]

        if not selected:

            messagebox.showwarning(
                "No Selection",
                "Please select duplicate files to delete."
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Move {len(selected)} selected duplicate "
            f"files to the Recycle Bin?\n\n"
            "One matching copy will be preserved."
        )

        if not confirm:
            return

        deleted = 0
        errors = 0

        for item in selected:

            try:
                file = item["path"]
                original = item["original"]

                # Recheck both files before deleting
                if (
                    not file.is_file()
                    or not original.is_file()
                    or file.is_symlink()
                    or original.is_symlink()
                    or self.calculate_hash(file) != item["hash"]
                    or self.calculate_hash(original) != item["hash"]
                ):
                    errors += 1
                    continue

                send2trash(str(file))
                deleted += 1

            except Exception:
                errors += 1

        self.find_duplicates(show_message=False)

        self.status.configure(
            text=f"● {deleted} duplicate files removed"
        )

        messagebox.showinfo(
            "Deletion Complete",
            f"Successfully removed: {deleted}\n"
            f"Failed or changed files: {errors}\n\n"
            "Removed files can be restored from "
            "the Recycle Bin."
        )

    # ================= HELPER FUNCTIONS =================

    def clear_results(self):

        for widget in self.results.winfo_children():
            widget.destroy()

        self.duplicate_items = []

    def format_size(self, size):

        for unit in ["B", "KB", "MB", "GB", "TB"]:

            if size < 1024 or unit == "TB":
                return f"{size:.2f} {unit}"

            size /= 1024


# ================= RUN APPLICATION =================

if __name__ == "__main__":

    app = FileFlow()
    app.mainloop()
