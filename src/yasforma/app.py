"""Cross-platform desktop UI for the locally bundled MarkItDown engine."""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import os
import queue
import shlex
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from . import VERSION
from .converter import convert_one
from .ollama import list_models, summarize_markdown, DEFAULT_MODEL
from .paths import source_items
from .settings import load_settings, save_settings
from .updates import latest_versions, RELEASES, installed_engine_version

POLICY_LABELS = {
    "skip": "Skip existing",
    "suffix": "Rename with suffix",
    "overwrite": "Overwrite",
}
LABEL_TO_POLICY = {v: k for k, v in POLICY_LABELS.items()}

# Yasora Design System v0.4.0 (f49689c) Midnight glass dark ramp; YasForma accent = blue-300
BG = "#070707"
SURFACE = "#0F0F0F"
RAISED = "#1D1D1D"
BORDER = "#262626"
TEXT = "#F5F5F5"
SECONDARY = "#C7C7C7"
MUTED = "#989898"
ACCENT = "#7DB4EE"
ACCENT_HOVER = "#9CC6F3"
ACCENT_TEXT = "#1B1B1A"
HOVER = "#262626"
EDITOR_BG = "#0B0B0B"


NAV_BREAKPOINT = 720  # px; below this the nav bar sits at the bottom, otherwise it floats on top


def nav_placement(width: int) -> str:
    return "top" if width >= NAV_BREAKPOINT else "bottom"


def _ui_font() -> str:
    if sys.platform == "darwin":
        return "SF Pro Text"
    if sys.platform == "win32":
        return "Segoe UI"
    return "DejaVu Sans"


def _mono_font() -> str:
    if sys.platform == "darwin":
        return "Menlo"
    if sys.platform == "win32":
        return "Consolas"
    return "DejaVu Sans Mono"


class Studio:
    def __init__(self, root: tk.Tk, initial_path: str | None = None):
        self.root = root
        self.sources: list[Path] = []
        self.row_paths: dict[str, Path] = {}
        self.row_by_key: dict[str, str] = {}
        self.row_status: dict[str, str] = {}
        self.output_map: dict[str, Path] = {}
        self.events: queue.Queue = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self.active_preview: Path | None = None
        self.settings = load_settings()
        self.output = tk.StringVar(value=self.settings["output_dir"])
        self.collision_policy = tk.StringVar(value=POLICY_LABELS[self.settings["collision_policy"]])
        self.status = tk.StringVar(value="Ready — conversions run locally on your device")
        self.counter = tk.StringVar(value="0 selected")
        self.preview_title = tk.StringVar(value="Markdown preview")
        self.root.title(f"YasForma {VERSION}")
        self.root.geometry("1200x800")
        self.root.minsize(1040, 720)
        self.root.configure(bg=BG)
        self._icon()
        self._build()
        self._bind_drop_handlers()
        if initial_path:
            self.add_sources([Path(initial_path)])
        self.root.after(100, self._drain_events)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _icon(self) -> None:
        asset = Path(__file__).parent / "assets" / "yasforma.png"
        try:
            self.root._yasforma_icon = tk.PhotoImage(file=str(asset))
            self.root.iconphoto(True, self.root._yasforma_icon)
        except (OSError, tk.TclError):
            pass
        if sys.platform == "win32":
            try:
                self.root.iconbitmap(str(Path(__file__).parent / "assets" / "yasforma.ico"))
            except tk.TclError:
                pass

    def _draw_jasmine_mark(self, parent: tk.Widget) -> tk.Canvas:
        canvas = tk.Canvas(parent, width=32, height=32, bg=BG, highlightthickness=0)
        canvas.create_oval(2, 2, 30, 30, fill=SURFACE, outline=BORDER, width=1)
        cx, cy = 16.0, 16.0
        for i in range(5):
            angle = math.radians(-90 + i * 72)
            px = cx + 6.5 * math.cos(angle)
            py = cy + 6.5 * math.sin(angle)
            canvas.create_oval(px - 3.2, py - 3.2, px + 3.2, py + 3.2, fill=TEXT, outline="")
        canvas.create_oval(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, fill=ACCENT, outline="")
        return canvas

    def _build(self) -> None:
        ui = _ui_font()
        mono = _mono_font()
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Y.TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE)
        style.configure("Y.TLabel", background=BG, foreground=TEXT, font=(ui, 10))
        style.configure("Secondary.TLabel", background=BG, foreground=SECONDARY, font=(ui, 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=(ui, 9))
        style.configure("CardMuted.TLabel", background=SURFACE, foreground=SECONDARY, font=(ui, 10))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=(ui, 16, "bold"))
        style.configure("Y.TButton", background=RAISED, foreground=TEXT, padding=(12, 6), borderwidth=0, font=(ui, 10))
        style.map("Y.TButton", background=[("active", HOVER), ("disabled", SURFACE)], foreground=[("disabled", MUTED)])
        style.configure("Accent.TButton", background=ACCENT, foreground=ACCENT_TEXT, padding=(16, 6), borderwidth=0, font=(ui, 10, "bold"))
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", BORDER)], foreground=[("disabled", MUTED)])
        style.configure("Y.TEntry", fieldbackground=RAISED, foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=8)
        style.configure("Y.TCombobox", fieldbackground=RAISED, background=RAISED, foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=6)
        style.map("Y.TCombobox", fieldbackground=[("readonly", RAISED)], foreground=[("readonly", TEXT)], selectbackground=[("readonly", RAISED)], selectforeground=[("readonly", TEXT)])
        style.configure("Y.Horizontal.TProgressbar", background=ACCENT, troughcolor=SURFACE, bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT, thickness=6)
        style.configure("Y.Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT, rowheight=28, borderwidth=0, font=(ui, 9))
        style.configure("Y.Treeview.Heading", background=RAISED, foreground=SECONDARY, borderwidth=0, padding=(8, 6), font=(ui, 9, "bold"))
        style.map("Y.Treeview", background=[("selected", HOVER)], foreground=[("selected", TEXT)])
        style.configure("Y.TPanedwindow", background=BG)

        root_frame = ttk.Frame(self.root, style="Y.TFrame", padding=(24, 20))
        root_frame.pack(fill="both", expand=True)

        style.configure("Nav.TButton", background=SURFACE, foreground=SECONDARY, padding=(16, 6), borderwidth=0, font=(ui, 10))
        style.map("Nav.TButton", background=[("active", HOVER)])
        style.configure("NavActive.TButton", background=RAISED, foreground=TEXT, padding=(16, 6), borderwidth=0, font=(ui, 10))
        style.configure("Bar.TFrame", background=SURFACE)
        style.configure("BarTitle.TLabel", background=SURFACE, foreground=TEXT, font=(ui, 14, "bold"))
        style.configure("BarMuted.TLabel", background=SURFACE, foreground=SECONDARY, font=(ui, 10))

        # Floating nav bar: a hairline-bordered surface inset from the window edges.
        self.nav = tk.Frame(root_frame, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=8)
        self.nav_mark = self._draw_jasmine_mark(self.nav)
        self.nav_mark.configure(bg=SURFACE)
        self.nav_mark.pack(side="left", padx=(0, 12))
        title_col = ttk.Frame(self.nav, style="Bar.TFrame")
        title_col.pack(side="left")
        ttk.Label(title_col, text="YasForma", style="BarTitle.TLabel").pack(anchor="w")
        ttk.Label(title_col, text=f"Local conversion · MarkItDown {installed_engine_version()}", style="BarMuted.TLabel").pack(anchor="w")
        ttk.Button(self.nav, text="Check updates", style="Y.TButton", command=self._check_updates).pack(side="right")
        self.nav_tabs = {}
        tabs = ttk.Frame(self.nav, style="Bar.TFrame")
        tabs.pack(side="left", padx=(32, 0))
        for name in ("Convert", "Preview"):
            btn = ttk.Button(tabs, text=name, style="Nav.TButton", command=lambda n=name: self._select_nav(n))
            btn.pack(side="left", padx=(0, 4))
            self.nav_tabs[name] = btn
        self.nav_side = ""
        self.root.bind("<Configure>", self._place_nav, add="+")

        self.panes = panes = tk.PanedWindow(root_frame, orient="horizontal", bg=BG, bd=0, sashwidth=8, sashrelief="flat", opaqueresize=True)
        panes.pack(fill="both", expand=True)

        left = ttk.Frame(panes, style="Y.TFrame", padding=(0, 0, 12, 0))
        right = tk.Frame(panes, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=12)
        # Pane floors keep every toolbar button readable at the smallest window size.
        panes.add(left, minsize=580, stretch="always", width=640)
        panes.add(right, minsize=340, stretch="always")

        self._place_nav()
        self._select_nav("Convert", focus=False)
        actions = ttk.Frame(left, style="Y.TFrame")
        actions.pack(fill="x", pady=(0, 12))
        ttk.Button(actions, text="Add files", width=10, style="Y.TButton", command=self._select_files).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Add folder", width=10, style="Y.TButton", command=self._select_folder).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Remove", width=10, style="Y.TButton", command=self._remove_selected).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Clear done", width=10, style="Y.TButton", command=self._clear_done).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Clear", width=10, style="Y.TButton", command=self._clear).pack(side="left")

        table_box = tk.Frame(left, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        table_box.pack(fill="both", expand=True)
        columns = ("name", "type", "status", "location")
        self.table = ttk.Treeview(table_box, columns=columns, show="headings", style="Y.Treeview", height=8)
        for key, heading, width in [
            ("name", "Name", 180),
            ("type", "Kind", 64),
            ("status", "Status", 92),
            ("location", "Folder", 220),
        ]:
            self.table.heading(key, text=heading)
            self.table.column(key, width=width, minwidth=56, stretch=key == "location")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self._on_select_row)

        outrow = ttk.Frame(left, style="Y.TFrame")
        outrow.pack(fill="x", pady=(12, 8))
        ttk.Label(outrow, text="Output", style="Secondary.TLabel").pack(side="left", padx=(0, 12))
        ttk.Entry(outrow, textvariable=self.output, style="Y.TEntry").pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(outrow, text="Browse", width=10, style="Y.TButton", command=self._browse_output).pack(side="left")

        toggles = ttk.Frame(left, style="Y.TFrame")
        toggles.pack(fill="x", pady=(0, 12))
        ttk.Label(toggles, text="Existing files", style="Secondary.TLabel").pack(side="left", padx=(0, 10))
        policy_box = ttk.Combobox(
            toggles,
            textvariable=self.collision_policy,
            values=list(POLICY_LABELS.values()),
            state="readonly",
            width=20,
            style="Y.TCombobox",
        )
        policy_box.pack(side="left")
        policy_box.bind("<<ComboboxSelected>>", lambda _e: self._persist_settings())

        self.progress = ttk.Progressbar(left, style="Y.Horizontal.TProgressbar", mode="determinate")
        self.progress.pack(fill="x", pady=(0, 8))
        status_row = ttk.Frame(left, style="Y.TFrame")
        status_row.pack(fill="x", pady=(0, 12))
        ttk.Label(status_row, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        ttk.Label(status_row, textvariable=self.counter, style="Muted.TLabel").pack(side="right")

        control = ttk.Frame(left, style="Y.TFrame")
        control.pack(fill="x", pady=(0, 12))
        self.convert_button = ttk.Button(control, text="Convert to Markdown", style="Accent.TButton", command=self._start)
        self.convert_button.pack(side="left", padx=(0, 8))
        self.retry_button = ttk.Button(control, text="Retry failed", width=12, style="Y.TButton", command=self._retry_failed, state="disabled")
        self.retry_button.pack(side="left", padx=(0, 8))
        self.cancel_button = ttk.Button(control, text="Cancel", width=12, style="Y.TButton", command=self.cancel.set, state="disabled")
        self.cancel_button.pack(side="left", padx=(0, 8))
        ttk.Button(control, text="Open output", width=12, style="Y.TButton", command=self._open_output).pack(side="left")

        log_box = tk.Frame(left, bg=EDITOR_BG, highlightbackground=BORDER, highlightthickness=1)
        log_box.pack(fill="both", expand=False)
        self.log = tk.Text(
            log_box,
            height=5,
            bg=EDITOR_BG,
            fg=SECONDARY,
            insertbackground=TEXT,
            relief="flat",
            font=(mono, 9),
            wrap="word",
            padx=12,
            pady=8,
        )
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")
        self._log("Ready. Add files or a folder to begin.")

        preview_bar = ttk.Frame(right, style="Card.TFrame")
        preview_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(preview_bar, textvariable=self.preview_title, style="CardMuted.TLabel").pack(anchor="w", pady=(0, 8))
        preview_actions = ttk.Frame(preview_bar, style="Card.TFrame")
        preview_actions.pack(fill="x")
        self.save_preview_btn = ttk.Button(preview_actions, text="Save edits", width=10, style="Y.TButton", command=self._save_preview, state="disabled")
        self.save_preview_btn.pack(side="right")
        ttk.Button(preview_actions, text="Copy", width=10, style="Y.TButton", command=self._copy_preview).pack(side="right", padx=(0, 8))
        ttk.Button(preview_actions, text="Summarize", width=10, style="Y.TButton", command=self._summarize_preview).pack(side="right", padx=(0, 8))

        editor_box = tk.Frame(right, bg=EDITOR_BG, highlightbackground=BORDER, highlightthickness=1)
        editor_box.pack(fill="both", expand=True)
        self.editor = tk.Text(
            editor_box,
            bg=EDITOR_BG,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=(mono, 10),
            wrap="word",
            padx=12,
            pady=12,
        )
        self.editor.pack(fill="both", expand=True)
        self.editor.insert("1.0", "Converted Markdown will appear here for review and editing.\n\nOriginal source files are never modified.")

    def _place_nav(self, _event: object = None) -> None:
        side = nav_placement(self.root.winfo_width())
        if side == self.nav_side:
            return
        self.nav_side = side
        self.nav.pack_forget()
        # Re-anchor against the panes so the bar lands first (top) or last (bottom).
        self.nav.pack(side=side, fill="x", pady=(0, 16) if side == "top" else (16, 0), **({"before": self.panes} if side == "top" else {}))

    def _select_nav(self, name: str, focus: bool = True) -> None:
        for key, btn in self.nav_tabs.items():
            btn.configure(style="NavActive.TButton" if key == name else "Nav.TButton")
        if focus:
            (self.table if name == "Convert" else self.editor).focus_set()

    def _bind_drop_handlers(self) -> None:
        if sys.platform == "darwin":
            try:
                self.root.createcommand("::tk::mac::OpenDocument", lambda *paths: self.add_sources([Path(p) for p in paths]))
            except tk.TclError:
                pass
        # Optional tkinterdnd2 support when present; standard Tkinter falls back gracefully.
        if hasattr(self.table, "drop_target_register") and hasattr(self.table, "dnd_bind"):
            try:
                self.table.drop_target_register("DND_Files")
                self.table.dnd_bind("<<Drop>>", self._on_tkdnd_drop)
            except tk.TclError:
                pass

    def _on_tkdnd_drop(self, event: object) -> None:
        data = getattr(event, "data", "")
        if not isinstance(data, str) or not data.strip():
            return
        try:
            tokens = self.root.tk.splitlist(data)
        except tk.TclError:
            tokens = shlex.split(data)
        self.add_sources([Path(p) for p in tokens])

    def _log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_row_status(self, iid: str, status: str) -> None:
        if not self.table.exists(iid):
            return
        self.row_status[iid] = status
        vals = list(self.table.item(iid, "values"))
        if len(vals) == 4:
            vals[2] = status
            self.table.item(iid, values=vals)

    def _update_retry_state(self) -> None:
        has_failed = any(s == "Failed" for s in self.row_status.values())
        self.retry_button.configure(state="normal" if (has_failed and not self.busy) else "disabled")

    def _load_preview(self, md_path: Path) -> None:
        if not md_path.is_file():
            return
        try:
            content = md_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return
        self.active_preview = md_path
        self.preview_title.set(md_path.name)
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", content)
        self.save_preview_btn.configure(state="normal")

    def _on_select_row(self, _event: object = None) -> None:
        selected = self.table.selection()
        if not selected:
            return
        target = self.output_map.get(selected[0])
        if target:
            self._load_preview(target)

    def _save_preview(self) -> None:
        if not self.active_preview:
            return
        try:
            content = self.editor.get("1.0", "end-1c")
            self.active_preview.write_text(content, encoding="utf-8", newline="\n")
            self.status.set(f"Saved edits to {self.active_preview.name}")
            self._log(f"SAVED: {self.active_preview.name}")
        except OSError as exc:
            messagebox.showerror("Save failed", str(exc))

    def _copy_preview(self) -> None:
        content = self.editor.get("1.0", "end-1c").strip()
        if not content:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.status.set("Copied Markdown to clipboard")

    def _summarize_preview(self) -> None:
        content = self.editor.get("1.0", "end-1c").strip()
        if not content:
            messagebox.showinfo("Local summary", "Convert or open a Markdown document first.")
            return
        if not messagebox.askyesno(
            "Optional local AI (Ollama)",
            "Send the previewed Markdown to your local Ollama server (127.0.0.1:11434)?\n\n"
            "Local AI is disabled by default and no data leaves your device.",
        ):
            return
        self.status.set("Summarizing locally with Ollama...")

        def _run() -> None:
            models = list_models(enabled=True)
            model = models[0] if models else DEFAULT_MODEL
            res = summarize_markdown(content, enabled=True, model=model)
            self.events.put(("ollama", (model, res)))

        threading.Thread(target=_run, daemon=True).start()

    def add_sources(self, paths: list[Path]) -> None:
        if self.busy:
            return
        for p in paths:
            path = p.expanduser().absolute()
            key = os.path.normcase(str(path))
            if path.exists() and not path.is_symlink() and key not in self.row_by_key:
                self.sources.append(path)
                iid = self.table.insert("", "end", values=(path.name, "Folder" if path.is_dir() else "File", "Queued", str(path.parent)))
                self.row_paths[iid] = path
                self.row_by_key[key] = iid
                self.row_status[iid] = "Queued"
        self.counter.set(f"{len(self.sources)} selected")
        self._update_retry_state()

    def _remove_selected(self) -> None:
        if self.busy:
            return
        for iid in self.table.selection():
            path = self.row_paths.pop(iid, None)
            if path:
                key = os.path.normcase(str(path))
                self.row_by_key.pop(key, None)
                self.sources = [s for s in self.sources if os.path.normcase(str(s)) != key]
            self.row_status.pop(iid, None)
            self.output_map.pop(iid, None)
            self.table.delete(iid)
        self.counter.set(f"{len(self.sources)} selected")
        self._update_retry_state()

    def _clear_done(self) -> None:
        if self.busy:
            return
        done_iids = [iid for iid, st in list(self.row_status.items()) if st in {"Converted", "Skipped"}]
        for iid in done_iids:
            path = self.row_paths.pop(iid, None)
            if path:
                key = os.path.normcase(str(path))
                self.row_by_key.pop(key, None)
                self.sources = [s for s in self.sources if os.path.normcase(str(s)) != key]
            self.row_status.pop(iid, None)
            self.output_map.pop(iid, None)
            if self.table.exists(iid):
                self.table.delete(iid)
        self.counter.set(f"{len(self.sources)} selected")
        self._update_retry_state()

    def _select_files(self) -> None:
        chosen = filedialog.askopenfilenames(title="Select documents")
        self.add_sources([Path(p) for p in chosen])

    def _select_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select folder to convert")
        if folder:
            self.add_sources([Path(folder)])

    def _persist_settings(self) -> None:
        out_val = self.output.get().strip()
        if out_val:
            self.settings["output_dir"] = out_val
        self.settings["collision_policy"] = LABEL_TO_POLICY.get(self.collision_policy.get(), "skip")
        save_settings(self.settings)

    def _browse_output(self) -> None:
        folder = filedialog.askdirectory(title="Select Markdown destination", initialdir=str(Path.home()))
        if folder:
            self.output.set(folder)
            self._persist_settings()

    def _clear(self) -> None:
        if self.busy:
            return
        self.sources.clear()
        self.row_paths.clear()
        self.row_by_key.clear()
        self.row_status.clear()
        self.output_map.clear()
        for entry in self.table.get_children():
            self.table.delete(entry)
        self.counter.set("0 selected")
        self._update_retry_state()

    def _start(self) -> None:
        self._run_queue(self.sources)

    def _retry_failed(self) -> None:
        failed_paths = [self.row_paths[iid] for iid, st in self.row_status.items() if st == "Failed" and iid in self.row_paths]
        if not failed_paths:
            return
        self._run_queue(failed_paths)

    def _run_queue(self, selected_sources: list[Path]) -> None:
        if self.busy:
            return
        if not selected_sources:
            messagebox.showinfo("Select documents", "Add at least one file or folder first.")
            return
        destination = Path(self.output.get().strip()).expanduser()
        if not str(destination).strip():
            messagebox.showerror("Output folder", "Choose a valid output directory.")
            return
        if not destination.is_absolute():
            messagebox.showerror("Output folder", "Use an absolute output directory.")
            return
        # Map each discovered item back to its queue row (file or parent folder)
        work_items: list[tuple[str, Path, Path]] = []
        for src in selected_sources:
            key = os.path.normcase(str(src))
            iid = self.row_by_key.get(key, "")
            pairs = source_items([src], destination)
            if not pairs and iid:
                self._set_row_status(iid, "Skipped")
                continue
            if iid:
                self._set_row_status(iid, "Queued")
            for item_src, rel in pairs:
                work_items.append((iid, item_src, rel))
        if not work_items:
            messagebox.showinfo("No supported documents", "No matching files found. Check the selected paths.")
            return
        self.busy = True
        self.cancel.clear()
        self.convert_button.configure(state="disabled")
        self.retry_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.progress.configure(maximum=len(work_items), value=0)
        self.status.set(f"Converting {len(work_items)} document(s)...")
        self._persist_settings()
        policy = LABEL_TO_POLICY.get(self.collision_policy.get(), "skip")
        thread = threading.Thread(target=self._worker, args=(work_items, destination, policy), daemon=True)
        thread.start()

    def _worker(self, items: list[tuple[str, Path, Path]], output: Path, policy: str) -> None:
        done = skipped = failed = 0
        last_output: Path | None = None
        failed_iids: set[str] = set()
        for iid, source, relative in items:
            if self.cancel.is_set():
                break
            if iid and iid not in failed_iids:
                self.events.put(("row_status", (iid, "Converting")))
            target = output / relative
            try:
                kind = convert_one(source, target, collision_policy=policy)
                if kind == "converted":
                    done += 1
                    row_state = "Converted"
                else:
                    skipped += 1
                    row_state = "Skipped"
                last_output = target
                if iid:
                    effective_state = "Failed" if iid in failed_iids else row_state
                    self.events.put(("converted", (iid, effective_state, str(target))))
                self.events.put(("log", f"{kind.upper()}: {source.name} -> {relative}"))
            except Exception as exc:
                failed += 1
                if iid:
                    failed_iids.add(iid)
                    self.events.put(("row_status", (iid, "Failed")))
                self.events.put(("log", f"ERROR: {source}: {type(exc).__name__}: {exc}"))
            self.events.put(("progress", done + skipped + failed))
        self.events.put(("finished", (done, skipped, failed, self.cancel.is_set(), str(last_output) if last_output else "")))

    def _drain_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._log(str(payload))
                elif kind == "row_status":
                    iid, state = payload
                    self._set_row_status(iid, state)
                elif kind == "converted":
                    iid, row_state, target_str = payload
                    self._set_row_status(iid, row_state)
                    self.output_map[iid] = Path(target_str)
                elif kind == "progress":
                    self.progress.configure(value=payload)
                elif kind == "finished":
                    converted, skipped, failed, cancelled, last_str = payload
                    self.status.set(f"{'Cancelled' if cancelled else 'Finished'} — {converted} converted, {skipped} skipped, {failed} failed")
                    self._log(self.status.get())
                    self.busy = False
                    self.convert_button.configure(state="normal")
                    self.cancel_button.configure(state="disabled")
                    self._update_retry_state()
                    if last_str:
                        self._load_preview(Path(last_str))
                elif kind == "updates":
                    info = payload
                    offline = info["app_latest"] == "unavailable" and info["engine_latest"] == "unavailable"
                    self.status.set("Update check complete (offline)" if offline else "Update check complete")
                    open_page = messagebox.askyesno(
                        "Version information",
                        f"App installed: {info['app_installed']}\nApp release: {info['app_latest']}\n\n"
                        f"Engine installed: {info['engine_installed']}\nEngine on PyPI: {info['engine_latest']}\n\n"
                        "The engine is updated by installing a reviewed new YasForma app release. "
                        "Direct pip updates of frozen binaries are disabled.\n\nOpen YasForma Releases page?",
                    )
                    if open_page:
                        webbrowser.open(RELEASES)
                elif kind == "error":
                    messagebox.showerror("Update check", str(payload))
                elif kind == "ollama":
                    model, res = payload
                    if res.ok:
                        self.status.set(f"Local summary ready ({model})")
                        messagebox.showinfo(f"Local summary ({model})", res.text)
                    else:
                        self.status.set("Local Ollama unavailable")
                        messagebox.showinfo("Local summary", res.error)
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self._drain_events)

    def _open_output(self) -> None:
        directory = Path(self.output.get().strip()).expanduser()
        if not directory.is_dir():
            messagebox.showinfo("Output", "The output folder hasn't been created yet.")
            return
        try:
            if sys.platform == "win32":
                os.startfile(str(directory))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(directory)])
            else:
                subprocess.Popen(["xdg-open", str(directory)])
        except OSError as exc:
            messagebox.showerror("Open folder", str(exc))

    def _check_updates(self) -> None:
        self.status.set("Checking GitHub releases and PyPI...")
        threading.Thread(target=lambda: self.events.put(("updates", latest_versions())), daemon=True).start()

    def _close(self) -> None:
        if self.busy:
            if not messagebox.askyesno("Conversion in progress", "Cancel and close? The current document may finish processing."):
                return
            self.cancel.set()
        self._persist_settings()
        self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description="YasForma")
    parser.add_argument("--convert", metavar="PATH", help="Select a local file or folder from the Explorer context menu")
    parser.add_argument("--smoke-test", nargs=2, metavar=("INPUT", "OUTPUT"), help="Headless bundled-engine conversion test")
    parser.add_argument("--engine-version", action="store_true", help="Print the packaged MarkItDown version")
    parser.add_argument("path", nargs="?", help="Optional document opened from the operating system")
    args = parser.parse_args()
    if args.engine_version:
        print(installed_engine_version())
        return
    if args.smoke_test:
        try:
            state = convert_one(Path(args.smoke_test[0]), Path(args.smoke_test[1]), overwrite=True)
            if state != "converted" or not Path(args.smoke_test[1]).is_file():
                raise RuntimeError("Smoke-test Markdown file missing")
            print("YASFORMA_SMOKE_TEST_OK", installed_engine_version())
        except Exception as exc:
            print(f"YASFORMA_SMOKE_TEST_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
            raise SystemExit(1)
        return
    root = tk.Tk()
    Studio(root, args.convert or args.path)
    root.mainloop()
