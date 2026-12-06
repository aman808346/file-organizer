
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from collections import defaultdict
from send2trash import send2trash
import hashlib
import shutil
import os
import sys
import subprocess

# ==========================================
# APPLICATION SETTINGS
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

CATEGORIES = {
    "Images": [
        ".jpg", ".jpeg", ".png", ".gif", ".webp",
        ".bmp", ".svg", ".heic", ".ico", ".tiff"
    ],
    "PDF": [".pdf"],
    "Documents": [
        ".doc", ".docx", ".txt", ".rtf", ".odt"
    ],
    "Videos": [
        ".mp4", ".mkv", ".avi", ".mov",
        ".wmv", ".flv", ".webm"
    ],
    "Audio": [
        ".mp3", ".wav", ".aac", ".flac", ".m4a"
    ],
    "Excel": [
        ".xlsx", ".xls", ".csv", ".ods"
    ],
    "Presentations": [".ppt", ".pptx", ".odp"],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz"
    ],
    "Programming": [
        ".py", ".java", ".cpp", ".c", ".html",
        ".css", ".js", ".json", ".xml", ".sql"
    ],
    "Applications": [".exe", ".msi", ".apk"]
}

CATEGORY_COLORS = {
    "Images": "#34D399",
    "PDF": "#F87171",
    "Documents": "#38BDF8",
    "Videos": "#A78BFA",
    "Audio": "#FB923C",
    "Excel": "#22C55E",
    "Presentations": "#FBBF24",
    "Archives": "#E879F9",
    "Programming": "#60A5FA",
    "Applications": "#94A3B8",
    "Others": "#CBD5E1"
}

BACKGROUND = ("#E2E8F0", "#0F172A")
PANEL = ("#FFFFFF", "#1E293B")
SURFACE = ("#F1F5F9", "#111827")
TEXT = ("#0F172A", "#F8FAFC")
MUTED = ("#475569", "#94A3B8")


# ==========================================
# MAIN APPLICATION
# ==========================================

class FileFlow(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(
            "FileFlow 2.0 - Smart File Management System"
        )
        self.geometry("1250x850")
        self.minsize(1000, 720)
        self.configure(fg_color=BACKGROUND)

        self.folder_path = None
        self.duplicate_items = []
        self.busy = False

        self.search_var = ctk.StringVar()
        self.category_var = ctk.StringVar(value="All Categories")

        self.create_ui()

    # ======================================
    # CREATE USER INTERFACE
    # ======================================

    def create_ui(self):

        # HEADER

        header = ctk.CTkFrame(
            self,
            fg_color=PANEL,
            corner_radius=15
        )
        header.pack(fill="x", padx=20, pady=(15, 8))

        brand = ctk.CTkFrame(
            header, fg_color="transparent"
        )
        brand.pack(side="left", padx=22, pady=12)

        ctk.CTkLabel(
            brand,
            text="📁 FileFlow 2.0",
            font=("Segoe UI", 32, "bold"),
            text_color="#0EA5E9"
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand,
            text="SMART FILE ORGANIZER & DUPLICATE FINDER",
            font=("Segoe UI", 12, "bold"),
            text_color=MUTED
        ).pack(anchor="w")

        ctk.CTkOptionMenu(
            header,
            values=["Dark", "Light", "System"],
            command=self.change_theme,
            width=110,
            fg_color="#2563EB"
        ).pack(side="right", padx=20)

        # DASHBOARD

        dashboard = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        dashboard.pack(fill="x", padx=15, pady=5)

        for i in range(4):
            dashboard.grid_columnconfigure(i, weight=1)

        self.total_label = self.create_card(
            dashboard, "TOTAL FILES",
            "0", "#0EA5E9", 0
        )

        self.organized_label = self.create_card(
            dashboard, "ORGANIZED FILES",
            "0", "#10B981", 1
        )

        self.duplicate_label = self.create_card(
            dashboard, "DUPLICATE COPIES",
            "0", "#F97316", 2
        )

        self.space_label = self.create_card(
            dashboard, "RECOVERABLE SPACE",
            "0 B", "#A855F7", 3
        )

        # FOLDER SELECTION

        folder_frame = ctk.CTkFrame(
            self,
            fg_color=PANEL,
            corner_radius=12
        )
        folder_frame.pack(fill="x", padx=20, pady=8)

        self.path_entry = ctk.CTkEntry(
            folder_frame,
            placeholder_text="Select a folder to get started...",
            height=43,
            font=("Segoe UI", 13),
            fg_color=SURFACE,
            border_color="#64748B"
        )
        self.path_entry.pack(
            side="left", fill="x",
            expand=True, padx=12, pady=12
        )
        self.path_entry.configure(state="readonly")

        self.browse_button = ctk.CTkButton(
            folder_frame,
            text="📂 Browse Folder",
            command=self.select_folder,
            height=43,
            width=160,
            font=("Segoe UI", 13, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8"
        )
        self.browse_button.pack(side="right", padx=12)

        # MAIN ACTION BUTTONS

        actions = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        actions.pack(fill="x", padx=20, pady=5)

        for i in range(3):
            actions.grid_columnconfigure(i, weight=1)

        self.organize_button = ctk.CTkButton(
            actions,
            text="📁 Organize Files",
            command=self.organize_files,
            height=46,
            corner_radius=10,
            font=("Segoe UI", 14, "bold"),
            fg_color="#059669",
            hover_color="#047857"
        )
        self.organize_button.grid(
            row=0, column=0, sticky="ew", padx=4
        )

        self.scan_button = ctk.CTkButton(
            actions,
            text="🔍 Find Duplicates",
            command=self.find_duplicates,
            height=46,
            corner_radius=10,
            font=("Segoe UI", 14, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8"
        )
        self.scan_button.grid(
            row=0, column=1, sticky="ew", padx=4
        )

        self.folder_button = ctk.CTkButton(
            actions,
            text="📂 Open Selected Folder",
            command=self.open_selected_folder,
            height=46,
            corner_radius=10,
            font=("Segoe UI", 14, "bold"),
            fg_color="#7C3AED",
            hover_color="#6D28D9"
        )
        self.folder_button.grid(
            row=0, column=2, sticky="ew", padx=4
        )

        # TAB VIEW

        self.tabs = ctk.CTkTabview(
            self,
            fg_color=PANEL,
            corner_radius=15,
            segmented_button_selected_color="#2563EB",
            segmented_button_selected_hover_color="#1D4ED8"
        )
        self.tabs.pack(
            fill="both", expand=True,
            padx=20, pady=10
        )

        self.tabs.add("Organized Files")
        self.tabs.add("Duplicate Files")

        self.create_organized_tab()
        self.create_duplicate_tab()

        # PROGRESS BAR

        self.progress = ctk.CTkProgressBar(
            self,
            height=7,
            progress_color="#0EA5E9"
        )
        self.progress.pack(
            fill="x", padx=25, pady=5
        )
        self.progress.set(0)

        # FOOTER

        footer = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        footer.pack(
            fill="x", padx=25, pady=(0, 10)
        )

        self.status = ctk.CTkLabel(
            footer,
            text="● System Ready",
            font=("Segoe UI", 12),
            text_color="#10B981"
        )
        self.status.pack(side="left")

        ctk.CTkLabel(
            footer,
            text="FileFlow 2.0 | Python College Project",
            font=("Segoe UI", 11),
            text_color=MUTED
        ).pack(side="right")

    # ======================================
    # DASHBOARD CARD
    # ======================================

    def create_card(self, parent, title, value, color, col):

        card = ctk.CTkFrame(
            parent,
            fg_color=PANEL,
            corner_radius=14,
            border_width=1,
            border_color=("#CBD5E1", "#334155")
        )
        card.grid(
            row=0, column=col,
            sticky="nsew", padx=5
        )

        ctk.CTkLabel(
            card,
            text=title,
            font=("Segoe UI", 11, "bold"),
            text_color=MUTED
        ).pack(anchor="w", padx=18, pady=(12, 0))

        label = ctk.CTkLabel(
            card,
            text=value,
            font=("Segoe UI", 30, "bold"),
            text_color=color
        )
        label.pack(
            anchor="w", padx=18, pady=(0, 12)
        )

        return label

    # ======================================
    # ORGANIZED FILES TAB
    # ======================================

    def create_organized_tab(self):

        tab = self.tabs.tab("Organized Files")

        ctk.CTkLabel(
            tab,
            text="Organized File Explorer",
            font=("Segoe UI", 21, "bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=10, pady=5)

        toolbar = ctk.CTkFrame(
            tab, fg_color="transparent"
        )
        toolbar.pack(fill="x", padx=5, pady=5)

        self.search_entry = ctk.CTkEntry(
            toolbar,
            textvariable=self.search_var,
            placeholder_text="Search files...",
            height=36,
            fg_color=SURFACE
        )
        self.search_entry.pack(
            side="left", fill="x",
            expand=True, padx=5
        )

        self.search_entry.bind(
            "<KeyRelease>",
            lambda event: self.show_organized_files()
        )

        ctk.CTkOptionMenu(
            toolbar,
            variable=self.category_var,
            values=["All Categories"] +
                   list(CATEGORIES.keys()) + ["Others"],
            command=lambda value: self.show_organized_files(),
            width=155,
            height=36
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            toolbar,
            text="↻ Refresh",
            command=self.refresh_files,
            width=100,
            height=36,
            fg_color="#7C3AED"
        ).pack(side="right", padx=5)

        self.organized_results = ctk.CTkScrollableFrame(
            tab,
            fg_color=SURFACE,
            corner_radius=10
        )
        self.organized_results.pack(
            fill="both", expand=True,
            padx=5, pady=8
        )

        self.empty_message(
            self.organized_results,
            "No organized files yet.\n"
            "Select a folder and click Organize Files."
        )

    # ======================================
    # DUPLICATE FILES TAB
    # ======================================

    def create_duplicate_tab(self):

        tab = self.tabs.tab("Duplicate Files")

        ctk.CTkLabel(
            tab,
            text="Duplicate File Manager",
            font=("Segoe UI", 21, "bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=10, pady=5)

        toolbar = ctk.CTkFrame(
            tab, fg_color="transparent"
        )
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(
            toolbar,
            text="✓ Select All",
            command=self.select_all,
            width=115,
            height=35,
            fg_color="#7C3AED"
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            toolbar,
            text="Deselect All",
            command=self.deselect_all,
            width=115,
            height=35,
            fg_color="#475569"
        ).pack(side="left", padx=4)

        self.selection_label = ctk.CTkLabel(
            toolbar,
            text="0 selected",
            text_color=MUTED,
            font=("Segoe UI", 12)
        )
        self.selection_label.pack(side="left", padx=12)

        self.delete_button = ctk.CTkButton(
            toolbar,
            text="🗑 Delete Selected",
            command=self.delete_selected,
            width=160,
            height=35,
            fg_color="#DC2626",
            hover_color="#B91C1C"
        )
        self.delete_button.pack(side="right", padx=5)

        self.results = ctk.CTkScrollableFrame(
            tab,
            fg_color=SURFACE,
            corner_radius=10
        )
        self.results.pack(
            fill="both", expand=True,
            padx=5, pady=8
        )

        self.empty_message(
            self.results,
            "Click Find Duplicates to scan your files."
        )

    # ======================================
    # SELECT FOLDER
    # ======================================

    def select_folder(self):

        if self.busy:
            return

        folder = filedialog.askdirectory(
            title="Select Folder to Manage"
        )

        if not folder:
            return

        self.folder_path = Path(folder).resolve()

        self.path_entry.configure(state="normal")
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, str(self.folder_path))
        self.path_entry.configure(state="readonly")

        self.search_var.set("")
        self.category_var.set("All Categories")

        self.clear_duplicates()
        self.progress.set(0)

        self.update_dashboard()
        self.show_organized_files()

        self.tabs.set("Organized Files")

        self.status.configure(
            text="● Folder selected successfully"
        )

    def check_folder(self):

        if self.folder_path is None:
            messagebox.showwarning(
                "Folder Required",
                "Please select a folder first."
            )
            return False

        if not self.folder_path.is_dir():
            messagebox.showerror(
                "Error",
                "Selected folder does not exist."
            )
            return False

        return True

    # ======================================
    # SAFE FILE SCANNING
    # ======================================

    def is_link(self, path):

        return (
            path.is_symlink()
            or getattr(
                path, "is_junction", lambda: False
            )()
        )

    def get_files(self):

        if self.folder_path is None:
            return []

        files = []

        for root, dirs, names in os.walk(
            self.folder_path, followlinks=False
        ):

            root_path = Path(root)

            dirs[:] = [
                name for name in dirs
                if not self.is_link(root_path / name)
            ]

            for name in names:

                file = root_path / name

                try:
                    if file.is_file() and not self.is_link(file):
                        files.append(file)
                except OSError:
                    continue

        return files

    # ======================================
    # FILE CATEGORY
    # ======================================

    def get_category(self, extension):

        for category, extensions in CATEGORIES.items():

            if extension.lower() in extensions:
                return category

        return "Others"

    def get_organized_groups(self):

        groups = {}

        if self.folder_path is None:
            return groups

        for category in list(CATEGORIES.keys()) + ["Others"]:

            folder = self.folder_path / category

            try:

                if not folder.is_dir() or self.is_link(folder):
                    continue

                files = sorted(
                    [
                        file for file in folder.iterdir()
                        if file.is_file()
                        and not self.is_link(file)
                    ],
                    key=lambda file: file.name.lower()
                )

                if files:
                    groups[category] = files

            except OSError:
                continue

        return groups

    # ======================================
    # ORGANIZE FILES
    # ======================================

    def organize_files(self):

        if self.busy or not self.check_folder():
            return

        try:

            files = [
                file for file in self.folder_path.iterdir()
                if file.is_file() and not self.is_link(file)
            ]

        except OSError as error:
            messagebox.showerror("Error", str(error))
            return

        if not files:

            self.show_organized_files()

            messagebox.showinfo(
                "Information",
                "No unorganized files found."
            )
            return

        confirm = messagebox.askyesno(
            "Organize Files",
            f"Organize {len(files)} files into "
            "format-wise folders?"
        )

        if not confirm:
            return

        self.set_busy(True)
        self.clear_duplicates()

        moved = 0
        failed = 0

        try:

            self.status.configure(
                text="● Organizing files..."
            )

            for index, file in enumerate(files):

                try:

                    category = self.get_category(file.suffix)

                    destination_folder = (
                        self.folder_path / category
                    )

                    if self.is_link(destination_folder):
                        raise OSError("Unsafe destination")

                    destination_folder.mkdir(exist_ok=True)

                    destination = destination_folder / file.name

                    number = 1

                    # Avoid overwriting existing files

                    while os.path.lexists(destination):

                        destination = destination_folder / (
                            f"{file.stem}_{number}{file.suffix}"
                        )
                        number += 1

                    shutil.move(
                        str(file), str(destination)
                    )

                    moved += 1

                except OSError:
                    failed += 1

                self.progress.set(
                    (index + 1) / len(files)
                )
                self.update_idletasks()

        finally:
            self.set_busy(False)

        self.search_var.set("")
        self.category_var.set("All Categories")

        self.update_dashboard()
        self.show_organized_files()
        self.tabs.set("Organized Files")

        self.status.configure(
            text=f"● {moved} files organized successfully"
        )

        messagebox.showinfo(
            "Organization Complete",
            f"Successfully organized: {moved}\n"
            f"Failed: {failed}\n\n"
            "Your files are now available in "
            "the Organized Files tab."
        )

    # ======================================
    # DISPLAY ORGANIZED FILES
    # ======================================

    def show_organized_files(self):

        if self.busy or self.folder_path is None:
            return

        self.clear_frame(self.organized_results)

        search = self.search_var.get().strip().lower()
        selected_category = self.category_var.get()

        groups = self.get_organized_groups()
        displayed = 0

        for category, files in groups.items():

            if (
                selected_category != "All Categories"
                and category != selected_category
            ):
                continue

            filtered_files = [
                file for file in files
                if search in file.name.lower()
            ]

            if not filtered_files:
                continue

            displayed += len(filtered_files)

            # Category heading

            category_header = ctk.CTkFrame(
                self.organized_results,
                fg_color=PANEL,
                corner_radius=9
            )
            category_header.pack(
                fill="x", padx=5, pady=(12, 4)
            )

            ctk.CTkLabel(
                category_header,
                text=f"📁 {category} "
                     f"({len(filtered_files)} Files)",
                font=("Segoe UI", 16, "bold"),
                text_color=CATEGORY_COLORS.get(
                    category, "#64748B"
                )
            ).pack(side="left", padx=14, pady=10)

            ctk.CTkButton(
                category_header,
                text="Open Folder",
                width=110,
                height=30,
                fg_color="#475569",
                command=lambda p=(
                    self.folder_path / category
                ): self.open_path(p)
            ).pack(side="right", padx=10)

            for file in filtered_files:
                self.add_organized_row(file)

        if displayed == 0:

            self.empty_message(
                self.organized_results,
                "No matching organized files found.\n"
                "Try another search or organize your files."
            )

    # ======================================
    # ORGANIZED FILE ROW
    # ======================================

    def add_organized_row(self, file):

        row = ctk.CTkFrame(
            self.organized_results,
            fg_color=PANEL,
            corner_radius=8
        )
        row.pack(fill="x", padx=10, pady=3)

        ctk.CTkLabel(
            row,
            text=self.get_file_icon(file),
            font=("Segoe UI Emoji", 24)
        ).pack(side="left", padx=12)

        details = ctk.CTkFrame(
            row, fg_color="transparent"
        )
        details.pack(
            side="left", fill="x",
            expand=True, pady=8
        )

        name_label = ctk.CTkLabel(
            details,
            text=file.name,
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT,
            wraplength=380,
            justify="left"
        )
        name_label.pack(anchor="w")

        name_label.bind(
            "<Double-Button-1>",
            lambda event, p=file: self.open_path(p)
        )

        extension = (
            file.suffix.upper().replace(".", "")
            or "UNKNOWN"
        )

        ctk.CTkLabel(
            details,
            text=f"Format: {extension}  |  "
                 f"Size: {self.get_file_size(file)}",
            font=("Segoe UI", 11),
            text_color=MUTED
        ).pack(anchor="w")

        ctk.CTkButton(
            row,
            text="Open File",
            width=95,
            height=32,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=lambda p=file: self.open_path(p)
        ).pack(side="right", padx=8, pady=10)

        ctk.CTkButton(
            row,
            text="Location",
            width=85,
            height=32,
            fg_color="#475569",
            command=lambda p=file.parent: self.open_path(p)
        ).pack(side="right", padx=3)

    # ======================================
    # SHA-256 HASH ALGORITHM
    # ======================================

    def calculate_hash(self, file_path):

        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:

            while True:

                block = file.read(1024 * 1024)

                if not block:
                    break

                sha256.update(block)

        return sha256.hexdigest()

    # ======================================
    # FIND DUPLICATE FILES
    # ======================================

    def find_duplicates(self, show_message=True):

        if self.busy or not self.check_folder():
            return

        self.set_busy(True)
        self.clear_duplicates(show_placeholder=False)

        self.tabs.set("Duplicate Files")
        self.progress.set(0)

        self.status.configure(
            text="● Scanning files..."
        )
        self.update_idletasks()

        files = self.get_files()

        size_groups = defaultdict(list)
        hash_groups = defaultdict(list)

        skipped = 0
        duplicate_count = 0
        recoverable_space = 0

        try:

            # Step 1: Group files by size

            for file in files:

                try:
                    size_groups[file.stat().st_size].append(file)
                except OSError:
                    skipped += 1

            # Step 2: Compare files with matching sizes

            candidates = [
                file
                for group in size_groups.values()
                if len(group) > 1
                for file in group
            ]

            # Step 3: Calculate SHA-256 hashes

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

            # Step 4: Display duplicate groups

            group_number = 1

            for file_hash, group in hash_groups.items():

                if len(group) < 2:
                    continue

                group.sort(
                    key=lambda file: (
                        len(file.name),
                        str(file).lower()
                    )
                )

                original = group[0]

                ctk.CTkLabel(
                    self.results,
                    text=f"DUPLICATE GROUP {group_number} "
                         f"• {len(group)} matching files",
                    font=("Segoe UI", 13, "bold"),
                    text_color="#0EA5E9"
                ).pack(
                    anchor="w",
                    padx=12, pady=(15, 5)
                )

                self.add_duplicate_row(
                    original, True, original, file_hash
                )

                for duplicate in group[1:]:

                    self.add_duplicate_row(
                        duplicate,
                        False,
                        original,
                        file_hash
                    )

                    duplicate_count += 1

                    try:
                        recoverable_space += (
                            duplicate.stat().st_size
                        )
                    except OSError:
                        pass

                group_number += 1

        finally:
            self.set_busy(False)

        self.total_label.configure(text=str(len(files)))

        self.duplicate_label.configure(
            text=str(duplicate_count)
        )

        self.space_label.configure(
            text=self.format_size(recoverable_space)
        )

        self.progress.set(1)

        if duplicate_count == 0:

            self.empty_message(
                self.results,
                "✓ No duplicate files detected."
            )

        self.status.configure(
            text=f"● Scan complete | "
                 f"{duplicate_count} duplicates | "
                 f"{skipped} skipped"
        )

        if show_message:

            messagebox.showinfo(
                "Scan Complete",
                f"Total files: {len(files)}\n"
                f"Duplicate copies: {duplicate_count}\n"
                f"Recoverable space: "
                f"{self.format_size(recoverable_space)}\n"
                f"Skipped files: {skipped}"
            )

    # ======================================
    # DUPLICATE FILE ROW
    # ======================================

    def add_duplicate_row(
        self, file, is_original, original, file_hash
    ):

        row = ctk.CTkFrame(
            self.results,
            fg_color=PANEL,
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
            command=self.update_selection_count
        )
        checkbox.pack(side="left", padx=10, pady=12)

        if is_original:
            checkbox.configure(state="disabled")

        ctk.CTkLabel(
            row,
            text=self.get_file_icon(file),
            font=("Segoe UI Emoji", 22)
        ).pack(side="left", padx=5)

        details = ctk.CTkFrame(
            row, fg_color="transparent"
        )
        details.pack(
            side="left", fill="x",
            expand=True, pady=8
        )

        ctk.CTkLabel(
            details,
            text=file.name,
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT,
            wraplength=350,
            justify="left"
        ).pack(anchor="w")

        ctk.CTkLabel(
            details,
            text=str(file),
            font=("Segoe UI", 10),
            text_color=MUTED,
            wraplength=400,
            justify="left"
        ).pack(anchor="w")

        ctk.CTkButton(
            row,
            text="Open",
            width=65,
            height=30,
            fg_color="#2563EB",
            command=lambda p=file: self.open_path(p)
        ).pack(side="right", padx=8)

        ctk.CTkLabel(
            row,
            text=self.get_file_size(file),
            font=("Segoe UI", 11),
            text_color=MUTED
        ).pack(side="right", padx=8)

        ctk.CTkLabel(
            row,
            text="KEEP" if is_original else "DUPLICATE",
            font=("Segoe UI", 10, "bold"),
            text_color=(
                "#10B981" if is_original else "#F97316"
            )
        ).pack(side="right", padx=8)

        if not is_original:

            self.duplicate_items.append({
                "path": file,
                "original": original,
                "hash": file_hash,
                "variable": variable
            })

    # ======================================
    # SELECT AND DESELECT DUPLICATES
    # ======================================

    def select_all(self):

        if self.busy:
            return

        for item in self.duplicate_items:
            item["variable"].set(True)

        self.update_selection_count()

    def deselect_all(self):

        if self.busy:
            return

        for item in self.duplicate_items:
            item["variable"].set(False)

        self.update_selection_count()

    def update_selection_count(self):

        count = sum(
            1 for item in self.duplicate_items
            if item["variable"].get()
        )

        self.selection_label.configure(
            text=f"{count} selected"
        )

    # ======================================
    # DELETE SELECTED DUPLICATE FILES
    # ======================================

    def delete_selected(self):

        if self.busy or not self.check_folder():
            return

        selected = [
            item for item in self.duplicate_items
            if item["variable"].get()
        ]

        if not selected:

            messagebox.showwarning(
                "No Selection",
                "Please select duplicate files first."
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Move {len(selected)} selected files "
            "to the Recycle Bin?\n\n"
            "One matching copy will be preserved."
        )

        if not confirm:
            return

        self.set_busy(True)

        deleted = 0
        failed = 0

        try:

            for index, item in enumerate(selected):

                try:

                    file = item["path"]
                    original = item["original"]

                    # Verify files are still inside
                    # the selected folder

                    file.resolve().relative_to(
                        self.folder_path
                    )

                    original.resolve().relative_to(
                        self.folder_path
                    )

                    # Recheck content before deletion

                    if (
                        not file.is_file()
                        or not original.is_file()
                        or self.is_link(file)
                        or self.is_link(original)
                        or self.calculate_hash(file)
                           != item["hash"]
                        or self.calculate_hash(original)
                           != item["hash"]
                    ):
                        failed += 1
                        continue

                    send2trash(str(file))
                    deleted += 1

                except Exception:
                    failed += 1

                self.progress.set(
                    (index + 1) / len(selected)
                )
                self.update_idletasks()

        finally:
            self.set_busy(False)

        # Refresh both tabs after deletion

        self.find_duplicates(show_message=False)
        self.update_dashboard()
        self.show_organized_files()

        self.status.configure(
            text=f"● {deleted} duplicate files removed"
        )

        messagebox.showinfo(
            "Deletion Complete",
            f"Successfully removed: {deleted}\n"
            f"Failed or changed files: {failed}\n\n"
            "Removed files can be restored from "
            "the Recycle Bin."
        )

    # ======================================
    # OPEN FILE OR FOLDER
    # ======================================

    def open_path(self, path):

        if self.busy:
            return

        path = Path(path)

        if not path.exists():

            messagebox.showerror(
                "File Not Found",
                "This file or folder no longer exists."
            )
            return

        # Allow normal media and document files.
        # Block direct execution of unknown programs.

        safe_extensions = {
            ".pdf", ".txt", ".doc", ".docx",
            ".rtf", ".odt", ".jpg", ".jpeg",
            ".png", ".gif", ".bmp", ".webp",
            ".heic", ".tiff", ".mp4", ".mkv",
            ".avi", ".mov", ".wmv", ".webm",
            ".mp3", ".wav", ".aac", ".flac",
            ".m4a", ".xlsx", ".xls", ".csv",
            ".ppt", ".pptx", ".zip", ".rar",
            ".7z", ".ods", ".odp"
        }

        if (
            path.is_file()
            and path.suffix.lower() not in safe_extensions
        ):

            messagebox.showwarning(
                "Safety Notice",
                "Direct opening is disabled for this "
                "file type.\nUse Location to access it."
            )
            return

        try:

            if sys.platform == "win32":
                os.startfile(str(path))

            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])

            else:
                subprocess.Popen(["xdg-open", str(path)])

            self.status.configure(
                text=f"● Open requested: {path.name}"
            )

        except Exception as error:

            messagebox.showerror(
                "Unable to Open",
                str(error)
            )

    def open_selected_folder(self):

        if self.check_folder():
            self.open_path(self.folder_path)

    # ======================================
    # DASHBOARD UPDATE
    # ======================================

    def update_dashboard(self):

        total = len(self.get_files())

        organized = sum(
            len(files)
            for files in self.get_organized_groups().values()
        )

        self.total_label.configure(text=str(total))

        self.organized_label.configure(
            text=str(organized)
        )

    def refresh_files(self):

        if self.busy or not self.check_folder():
            return

        self.update_dashboard()
        self.show_organized_files()

        self.status.configure(
            text="● File explorer refreshed"
        )

    # ======================================
    # HELPER FUNCTIONS
    # ======================================

    def change_theme(self, mode):

        ctk.set_appearance_mode(mode)

    def set_busy(self, busy):

        self.busy = busy

        state = "disabled" if busy else "normal"

        for button in [
            self.browse_button,
            self.organize_button,
            self.scan_button,
            self.delete_button,
            self.folder_button
        ]:
            button.configure(state=state)

    def clear_frame(self, frame):

        for widget in frame.winfo_children():
            widget.destroy()

    def clear_duplicates(self, show_placeholder=True):

        self.clear_frame(self.results)
        self.duplicate_items = []

        self.duplicate_label.configure(text="0")
        self.space_label.configure(text="0 B")

        self.update_selection_count()

        if show_placeholder:

            self.empty_message(
                self.results,
                "Click Find Duplicates to scan your files."
            )

    def empty_message(self, parent, text):

        ctk.CTkLabel(
            parent,
            text=text,
            font=("Segoe UI", 16),
            text_color=MUTED,
            justify="center"
        ).pack(pady=45)

    def format_size(self, size):

        for unit in ["B", "KB", "MB", "GB", "TB"]:

            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}"

            size /= 1024

    def get_file_size(self, file):

        try:
            return self.format_size(file.stat().st_size)
        except OSError:
            return "Unavailable"

    def get_file_icon(self, file):

        category = self.get_category(file.suffix)

        icons = {
            "Images": "🖼️",
            "PDF": "📕",
            "Documents": "📄",
            "Videos": "🎬",
            "Audio": "🎵",
            "Excel": "📊",
            "Presentations": "📽️",
            "Archives": "📦",
            "Programming": "💻",
            "Applications": "⚙️",
            "Others": "📃"
        }

        return icons.get(category, "📄")


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    app = FileFlow()
    app.mainloop()
