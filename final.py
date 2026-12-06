
import os
import hashlib
import shutil
import threading
import queue
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk
from send2trash import send2trash


# ==========================================
# APPLICATION SETTINGS
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

CATEGORIES = {
    "Images": "jpg jpeg png gif webp bmp heic svg",
    "PDF": "pdf",
    "Documents": "doc docx txt rtf odt",
    "Videos": "mp4 mkv avi mov wmv webm",
    "Audio": "mp3 wav aac flac m4a",
    "Excel": "xls xlsx csv ods",
    "Presentations": "ppt pptx odp",
    "Archives": "zip rar 7z tar gz",
    "Programming": "py java cpp c html css js json xml sql",
    "Applications": "exe msi"
}

EXT = {
    "." + extension: category
    for category, extensions in CATEGORIES.items()
    for extension in extensions.split()
}

SAFE = set(EXT) - {
    ".exe", ".msi", ".py", ".java", ".cpp",
    ".c", ".html", ".css", ".js", ".xml",
    ".sql", ".svg"
}


# ==========================================
# FILE HANDLING FUNCTIONS
# ==========================================

def linked(path):
    return (
        path.is_symlink()
        or getattr(path, "is_junction", lambda: False)()
    )


def files(root, stop):

    for base, dirs, names in os.walk(
        root, followlinks=False
    ):

        if stop.is_set():
            return

        dirs[:] = [
            d for d in dirs
            if not linked(Path(base) / d)
        ]

        for name in names:

            if stop.is_set():
                return

            path = Path(base) / name

            try:
                if not linked(path) and path.is_file():
                    yield path
            except OSError:
                continue


# Fast SHA-256 hashing

def digest(path, stop):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        while not stop.is_set():

            block = file.read(1024 * 1024)

            if not block:
                return sha256.hexdigest()

            sha256.update(block)

    return None


def size_text(size):

    for unit in ("B", "KB", "MB", "GB", "TB"):

        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"

        size /= 1024


# ==========================================
# MAIN APPLICATION
# ==========================================

class FileFlow(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("Smart File Manager")
        self.geometry("1200x780")
        self.minsize(950, 650)

        self.configure(
            fg_color=("#E2E8F0", "#0F172A")
        )

        self.root_path = None
        self.events = queue.Queue()
        self.stop = threading.Event()

        self.busy = False
        self.inventory = []
        self.matches = []
        self.maps = {}
        self.buttons = []
        self.pending = None

        self.create_ui()

        self.theme("Dark")

        # Check background results every 50 ms

        self.after(50, self.poll)

    # ======================================
    # USER INTERFACE
    # ======================================

    def create_ui(self):

        # HEADER

        header = ctk.CTkFrame(
            self, corner_radius=15
        )
        header.pack(
            fill="x", padx=20, pady=12
        )

        brand = ctk.CTkFrame(
            header, fg_color="transparent"
        )
        brand.pack(
            side="left", padx=20, pady=12
        )

        ctk.CTkLabel(
            brand,
            text="📁 Smart File Organizer",
            font=("Segoe UI", 32, "bold"),
            text_color="#38BDF8"
        ).pack(anchor="w")

        #ctk.CTkLabel(
        #    brand,
           # text="SMART FILE MANAGEMENT | PERFORMANCE EDITION",
          #  font=("Segoe UI", 12),
         #   text_color="#94A3B8"
       # ).pack(anchor="w")

        ctk.CTkOptionMenu(
            header,
            values=["Dark", "Light"],
            command=self.theme,
            width=110
        ).pack(side="right", padx=20)

        # DASHBOARD

        cards = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        cards.pack(fill="x", padx=20)

        self.stats = []

        titles = [
            "TOTAL FILES",
            "ORGANIZED FILES",
            "DUPLICATE COPIES",
            "RECOVERABLE SPACE"
        ]

        colors = [
            "#38BDF8",
            "#10B981",
            "#F97316",
            "#A855F7"
        ]

        for i, title in enumerate(titles):

            cards.grid_columnconfigure(i, weight=1)

            card = ctk.CTkFrame(
                cards, corner_radius=12
            )
            card.grid(
                row=0, column=i,
                sticky="ew", padx=4
            )

            ctk.CTkLabel(
                card,
                text=title,
                font=("Segoe UI", 12, "bold")
            ).pack(pady=(12, 0))

            label = ctk.CTkLabel(
                card,
                text="0" if i < 3 else "0 B",
                font=("Segoe UI", 30, "bold"),
                text_color=colors[i]
            )

            label.pack(pady=(0, 12))
            self.stats.append(label)

        # FOLDER SELECTION

        bar = ctk.CTkFrame(
            self, corner_radius=12
        )
        bar.pack(
            fill="x", padx=20, pady=10
        )

        self.path = ctk.CTkLabel(
            bar,
            text="Select a folder to begin...",
            anchor="w",
            font=("Segoe UI", 13)
        )

        self.path.pack(
            side="left", fill="x",
            expand=True, padx=12
        )

        self.button(
            bar, "Browse Folder",
            self.browse, "#2563EB"
        )

        # ACTION BUTTONS

        actions = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        actions.pack(fill="x", padx=20)

        action_buttons = [
            (
                "Organize Files",
                self.organize,
                "#059669"
            ),
            (
                "Find Duplicates",
                self.scan,
                "#2563EB"
            ),
            (
                "Refresh Files",
                self.refresh,
                "#7C3AED"
            ),
            (
                "Open Folder",
                lambda: self.open_path(self.root_path),
                "#475569"
            )
        ]

        for title, command, color in action_buttons:

            self.button(
                actions, title, command, color
            )

        self.cancel = ctk.CTkButton(
            actions,
            text="Cancel Operation",
            command=self.cancel_operation,
            state="disabled",
            fg_color="#B45309",
            height=38
        )
        self.cancel.pack(side="right", padx=4)

        # TABS

        self.tabs = ctk.CTkTabview(
            self, corner_radius=15
        )
        self.tabs.pack(
            fill="both", expand=True,
            padx=20, pady=8
        )

        organized_tab = self.tabs.add(
            "Organized Files"
        )

        duplicate_tab = self.tabs.add(
            "Duplicate Files"
        )

        # ORGANIZED FILES TOOLBAR

        tools = ctk.CTkFrame(
            organized_tab,
            fg_color="transparent"
        )
        tools.pack(fill="x")

        self.search = ctk.StringVar()

        entry = ctk.CTkEntry(
            tools,
            textvariable=self.search,
            placeholder_text="Search files...",
            height=36
        )
        entry.pack(
            side="left", fill="x",
            expand=True, padx=5
        )

        self.search.trace_add(
            "write",
            lambda *_: self.schedule_render()
        )

        self.category = ctk.StringVar(
            value="All Categories"
        )

        ctk.CTkOptionMenu(
            tools,
            variable=self.category,
            values=[
                "All Categories",
                *CATEGORIES,
                "Others"
            ],
            command=lambda _: self.schedule_render(),
            width=150
        ).pack(side="left", padx=5)

        self.tree = self.table(
            organized_tab,
            ("Name", "Category", "Size", "Location")
        )

        self.button(
            tools,
            "Open File",
            lambda: self.open_selected(self.tree),
            "#2563EB"
        )

        self.button(
            tools,
            "Location",
            lambda: self.open_selected(
                self.tree, True
            ),
            "#475569"
        )

        # DUPLICATE FILES TOOLBAR

        tools2 = ctk.CTkFrame(
            duplicate_tab,
            fg_color="transparent"
        )
        tools2.pack(fill="x")

        self.dup = self.table(
            duplicate_tab,
            ("Name", "Status", "Size", "Location")
        )

        self.button(
            tools2,
            "Select All Copies",
            self.select_copies,
            "#7C3AED"
        )

        self.button(
            tools2,
            "Deselect All",
            lambda: self.dup.selection_remove(
                *self.dup.selection()
            ),
            "#475569"
        )

        self.button(
            tools2,
            "Open File",
            lambda: self.open_selected(self.dup),
            "#2563EB"
        )

        self.button(
            tools2,
            "Delete Selected",
            self.delete,
            "#DC2626"
        )

        # PROGRESS BAR

        self.progress = ctk.CTkProgressBar(
            self,
            height=8,
            progress_color="#38BDF8"
        )

        self.progress.pack(
            fill="x", padx=24, pady=5
        )
        self.progress.set(0)

        # STATUS BAR

        self.status = ctk.CTkLabel(
            self,
            text="● System Ready",
            anchor="w",
            text_color="#10B981",
            font=("Segoe UI", 12)
        )
        self.status.pack(
            fill="x", padx=24, pady=(0, 8)
        )

    # ======================================
    # BUTTON DESIGN
    # ======================================

    def button(self, parent, text, command, color):

        button = ctk.CTkButton(
            parent,
            text=text,
            command=command,
            fg_color=color,
            height=38,
            corner_radius=8,
            font=("Segoe UI", 12, "bold")
        )

        button.pack(
            side="left", padx=4, pady=5
        )

        self.buttons.append(button)

    # ======================================
    # LIGHTWEIGHT FAST TABLE
    # ======================================

    def table(self, parent, columns):

        frame = ctk.CTkFrame(parent)

        frame.pack(
            fill="both", expand=True, pady=6
        )

        tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
            selectmode="extended"
        )

        scrollbar = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=tree.yview
        )

        tree.configure(
            yscrollcommand=scrollbar.set
        )

        widths = [260, 125, 95, 400]

        for column, width in zip(columns, widths):

            tree.heading(column, text=column)

            tree.column(
                column,
                width=width,
                stretch=column in ("Name", "Location")
            )

        scrollbar.pack(side="right", fill="y")

        tree.pack(fill="both", expand=True)

        tree.bind(
            "<Double-1>",
            lambda event: self.open_selected(tree)
        )

        self.maps[tree] = {}

        return tree

    # ======================================
    # DARK / LIGHT THEME
    # ======================================

    def theme(self, mode):

        ctk.set_appearance_mode(mode)

        dark = mode == "Dark"

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="#172337" if dark else "#FFFFFF",
            fieldbackground="#172337" if dark else "#FFFFFF",
            foreground="#E2E8F0" if dark else "#172337",
            rowheight=32,
            font=("Segoe UI", 11)
        )

        style.configure(
            "Treeview.Heading",
            background="#334155" if dark else "#DBEAFE",
            foreground="white" if dark else "#172337",
            font=("Segoe UI", 11, "bold")
        )

        style.map(
            "Treeview",
            background=[("selected", "#2563EB")],
            foreground=[("selected", "white")]
        )

    # ======================================
    # BROWSE FOLDER
    # ======================================

    def browse(self):

        if self.busy:
            return

        folder = filedialog.askdirectory(
            title="Select Folder"
        )

        if folder:

            self.root_path = Path(folder).resolve()

            self.path.configure(
                text=str(self.root_path)
            )

            self.inventory = []
            self.matches = []

            self.search.set("")
            self.category.set("All Categories")

            self.render()
            self.render_duplicates()

            self.refresh()

    # ======================================
    # BACKGROUND THREADING
    # ======================================

    def start(self, function):

        if self.busy:
            return

        if not self.root_path:

            messagebox.showwarning(
                "Folder Required",
                "Please select a folder first."
            )
            return

        self.busy = True
        self.stop.clear()

        self.progress.set(0)

        self.status.configure(
            text="● Working in background..."
        )

        for button in self.buttons:
            button.configure(state="disabled")

        self.cancel.configure(state="normal")

        root = self.root_path

        def run():

            try:

                result = function(root)

                self.events.put(
                    ("done", result)
                )

            except Exception as error:

                self.events.put(
                    ("error", str(error))
                )

        threading.Thread(
            target=run,
            daemon=True
        ).start()

    # ======================================
    # RECEIVE BACKGROUND RESULTS
    # ======================================

    def poll(self):

        try:

            for _ in range(100):

                kind, data = self.events.get_nowait()

                if kind == "progress":

                    self.progress.set(data)

                else:

                    self.busy = False

                    for button in self.buttons:

                        button.configure(
                            state="normal"
                        )

                    self.cancel.configure(
                        state="disabled"
                    )

                    if kind == "error":

                        self.status.configure(
                            text="● Operation failed"
                        )

                        messagebox.showerror(
                            "Error", data
                        )

                    else:

                        inventory, groups, msg, tab = data

                        self.inventory = inventory
                        self.matches = groups

                        self.render()
                        self.render_duplicates()

                        self.status.configure(text=msg)

                        self.progress.set(
                            0 if self.stop.is_set() else 1
                        )

                        if tab:
                            self.tabs.set(tab)

        except queue.Empty:
            pass

        self.after(50, self.poll)

    # ======================================
    # CANCEL OPERATION
    # ======================================

    def cancel_operation(self):

        self.stop.set()

        self.status.configure(
            text="● Cancelling operation..."
        )

    # ======================================
    # COLLECT FILE INFORMATION
    # ======================================

    def collect(self, root, allow_cancel=True):

        output = []

        stop = (
            self.stop if allow_cancel
            else threading.Event()
        )

        for path in files(root, stop):

            try:

                size = path.stat().st_size

                category = EXT.get(
                    path.suffix.lower(),
                    "Others"
                )

                output.append(
                    (path, size, category)
                )

            except OSError:
                continue

        return output

    # ======================================
    # REFRESH FILES
    # ======================================

    def refresh(self):

        def work(root):

            inventory = self.collect(root)

            message = (
                "● Refresh cancelled"
                if self.stop.is_set()
                else "● File list refreshed"
            )

            return (
                inventory,
                [],
                message,
                "Organized Files"
            )

        self.start(work)

    # ======================================
    # FAST FILE ORGANIZER
    # ======================================

    def organize(self):

        if self.busy:
            return

        if not self.root_path:

            messagebox.showwarning(
                "Folder Required",
                "Select a folder first."
            )
            return

        confirm = messagebox.askyesno(
            "Organize Files",
            "Move files into format-wise folders?"
        )

        if not confirm:
            return

        def work(root):

            paths = [
                path for path in root.iterdir()
                if path.is_file()
                and not linked(path)
            ]

            moved = 0
            failed = 0

            for index, path in enumerate(paths):

                if self.stop.is_set():
                    break

                try:

                    category = EXT.get(
                        path.suffix.lower(),
                        "Others"
                    )

                    folder = root / category

                    if linked(folder):
                        raise OSError("Unsafe folder")

                    folder.mkdir(exist_ok=True)

                    destination = folder / path.name

                    number = 1

                    # Prevent file overwriting

                    while os.path.lexists(destination):

                        destination = folder / (
                            f"{path.stem}_{number}"
                            f"{path.suffix}"
                        )

                        number += 1

                    shutil.move(
                        str(path),
                        str(destination)
                    )

                    moved += 1

                except OSError:
                    failed += 1

                # Reduce unnecessary GUI updates

                if index % 20 == 0:

                    self.events.put(
                        (
                            "progress",
                            (index + 1) / len(paths)
                        )
                    )

            message = (
                f"● {moved} files organized | "
                f"{failed} failed"
            )

            if self.stop.is_set():
                message += " | Cancelled"

            return (
                self.collect(root, allow_cancel=False),
                [],
                message,
                "Organized Files"
            )

        self.start(work)

    # ======================================
    # FAST PARALLEL DUPLICATE SCANNING
    # ======================================

    def scan(self):

        def work(root):

            inventory = self.collect(root)

            sizes = defaultdict(list)
            hashes = defaultdict(list)

            skipped = 0

            # Step 1: Group files by size

            for path, size, category in inventory:

                sizes[size].append(
                    (path, size)
                )

            # Step 2: Ignore unique-size files

            candidates = [
                item
                for group in sizes.values()
                if len(group) > 1
                for item in group
            ]

            # Step 3: Calculate SHA-256 hashes

            def task(item):

                try:

                    path, size = item

                    file_hash = digest(
                        path, self.stop
                    )

                    return item, file_hash

                except OSError:

                    return item, None

            # Four parallel workers

            with ThreadPoolExecutor(
                max_workers=4
            ) as pool:

                for offset in range(
                    0, len(candidates), 32
                ):

                    if self.stop.is_set():
                        break

                    batch = candidates[
                        offset:offset + 32
                    ]

                    for (path, size), file_hash in pool.map(
                        task, batch
                    ):

                        if file_hash:

                            hashes[
                                (size, file_hash)
                            ].append(path)

                        else:
                            skipped += 1

                    progress = min(
                        1,
                        (offset + len(batch))
                        / len(candidates)
                    )

                    self.events.put(
                        ("progress", progress)
                    )

            # Step 4: Create duplicate groups

            groups = []

            if not self.stop.is_set():

                for (size, file_hash), paths in hashes.items():

                    if len(paths) > 1:

                        paths = sorted(
                            paths,
                            key=lambda path: (
                                len(path.name),
                                str(path)
                            )
                        )

                        groups.append(
                            (size, file_hash, paths)
                        )

            count = sum(
                len(paths) - 1
                for size, file_hash, paths in groups
            )

            if self.stop.is_set():

                message = "● Scan cancelled"

            else:

                message = (
                    f"● Scan complete | "
                    f"{count} duplicate copies | "
                    f"{skipped} skipped"
                )

            return (
                inventory,
                groups,
                message,
                "Duplicate Files"
            )

        self.start(work)

    # ======================================
    # FAST SEARCH WITH DEBOUNCE
    # ======================================

    def schedule_render(self):

        if self.pending is not None:

            self.after_cancel(self.pending)

        def update():

            self.pending = None
            self.render()

        self.pending = self.after(
            180, update
        )

    # ======================================
    # BATCH TABLE RENDERING
    # ======================================

    def fill(self, tree, rows):

        self.maps[tree].clear()

        children = tree.get_children()

        if children:
            tree.delete(*children)

        token = object()
        tree.token = token

        # Display only 200 rows per GUI cycle

        def batch(index=0):

            if tree.token is not token:
                return

            for path, values, metadata in rows[
                index:index + 200
            ]:

                key = tree.insert(
                    "",
                    "end",
                    values=values
                )

                self.maps[tree][key] = (
                    path, metadata
                )

            if index + 200 < len(rows):

                self.after(
                    1,
                    lambda: batch(index + 200)
                )

        batch()

    # ======================================
    # DISPLAY ORGANIZED FILES
    # ======================================

    def render(self):

        query = self.search.get().lower()
        category_filter = self.category.get()

        rows = []
        organized = 0

        for path, size, category in self.inventory:

            if path.parent == self.root_path / category:

                organized += 1

            else:
                continue

            if query not in path.name.lower():
                continue

            if (
                category_filter != "All Categories"
                and category_filter != category
            ):
                continue

            rows.append(
                (
                    path,
                    (
                        path.name,
                        category,
                        size_text(size),
                        str(path.parent)
                    ),
                    None
                )
            )

        self.stats[0].configure(
            text=str(len(self.inventory))
        )

        self.stats[1].configure(
            text=str(organized)
        )

        self.fill(self.tree, rows)

    # ======================================
    # DISPLAY DUPLICATE FILES
    # ======================================

    def render_duplicates(self):

        rows = []
        count = 0
        space = 0

        for group_number, group in enumerate(
            self.matches, 1
        ):

            size, file_hash, paths = group

            count += len(paths) - 1
            space += size * (len(paths) - 1)

            for index, path in enumerate(paths):

                status = (
                    "KEEP" if index == 0
                    else "COPY"
                )

                metadata = (
                    None if index == 0
                    else (paths[0], file_hash)
                )

                rows.append(
                    (
                        path,
                        (
                            path.name,
                            f"{group_number} | {status}",
                            size_text(size),
                            str(path.parent)
                        ),
                        metadata
                    )
                )

        self.stats[2].configure(
            text=str(count)
        )

        self.stats[3].configure(
            text=size_text(space)
        )

        self.fill(self.dup, rows)

    # ======================================
    # SELECT ALL DUPLICATE COPIES
    # ======================================

    def select_copies(self):

        if self.busy:
            return

        keys = [
            key
            for key, (_, metadata)
            in self.maps[self.dup].items()
            if metadata
        ]

        self.dup.selection_set(keys)

        self.status.configure(
            text=f"● {len(keys)} copies selected"
        )

    # ======================================
    # SAFE DUPLICATE DELETION
    # ======================================

    def delete(self):

        if self.busy:
            return

        selected = [
            self.maps[self.dup][key]
            for key in self.dup.selection()
            if key in self.maps[self.dup]
            and self.maps[self.dup][key][1]
        ]

        if not selected:

            messagebox.showinfo(
                "Selection Required",
                "Select duplicate COPY rows first.\n"
                "KEEP rows are protected."
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Move {len(selected)} duplicate files "
            "to the Recycle Bin?\n\n"
            "One matching copy will be preserved."
        )

        if not confirm:
            return

        def work(root):

            done = 0
            failed = 0

            for index, item in enumerate(selected):

                if self.stop.is_set():
                    break

                path, metadata = item
                keep, file_hash = metadata

                try:

                    # Verify both files

                    for file in (path, keep):

                        file.resolve().relative_to(root)

                        if linked(file) or not file.is_file():

                            raise OSError(
                                "File changed"
                            )

                    # Recheck file content

                    if (
                        digest(path, self.stop) != file_hash
                        or digest(keep, self.stop) != file_hash
                        or self.stop.is_set()
                    ):

                        raise OSError(
                            "File content changed"
                        )

                    # Safe deletion

                    send2trash(str(path))

                    done += 1

                except Exception:
                    failed += 1

                self.events.put(
                    (
                        "progress",
                        (index + 1) / len(selected)
                    )
                )

            message = (
                f"● {done} removed | "
                f"{failed} skipped | "
                "Scan again to update duplicates"
            )

            if self.stop.is_set():
                message += " | Cancelled"

            return (
                self.collect(root, allow_cancel=False),
                [],
                message,
                "Duplicate Files"
            )

        self.start(work)

    # ======================================
    # OPEN SELECTED FILE
    # ======================================

    def open_selected(self, tree, location=False):

        if self.busy:
            return

        keys = tree.selection()

        if not keys:

            messagebox.showinfo(
                "Select File",
                "Please select a file first."
            )
            return

        if keys[0] in self.maps[tree]:

            path = self.maps[tree][keys[0]][0]

            if location:

                self.open_path(path.parent)

            else:

                self.open_path(path)

    # ======================================
    # OPEN FILE OR FOLDER
    # ======================================

    def open_path(self, path):

        if self.busy:
            return

        if not path:
            return

        try:

            if not path.exists():

                raise FileNotFoundError(
                    "File or folder no longer exists."
                )

            if (
                path.is_file()
                and path.suffix.lower() not in SAFE
            ):

                raise ValueError(
                    "Direct opening is disabled "
                    "for this file type.\n"
                    "Use the Location button."
                )

            # Open with Windows default application

            os.startfile(str(path))

            self.status.configure(
                text=f"● Opened: {path.name}"
            )

        except Exception as error:

            messagebox.showerror(
                "Cannot Open File",
                str(error)
            )


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    app = FileFlow()
    app.mainloop()
