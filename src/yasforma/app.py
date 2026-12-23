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
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from . import VERSION
from .converter import convert_one
from .ollama import list_models, summarize_markdown, DEFAULT_MODEL
from .paths import source_items
from .settings import load_settings, save_settings
from .widgets import (ACCENT, ACCENT_HOVER, ACCENT_TEXT, BG, BORDER, BORDER_STRONG, CARD_RADIUS, EDITOR_BG, HOVER, INNER_RADIUS,
                      MUTED, RAISED, SECONDARY, SURFACE, TEXT, PillButton, RoundBox, has_arabic, mono_font, ui_font)
from . import updater
from .update_ui import UpdatePrompt, UpdatesDialog
from . import openwith, rating
from .rating_ui import RatingDialog
from .settings import default_settings_path
from .updates import latest_versions, RELEASES, installed_engine_version

POLICY_LABELS = {
    "skip": "Skip existing",
    "suffix": "Rename with suffix",
    "overwrite": "Overwrite",
}
LABEL_TO_POLICY = {v: k for k, v in POLICY_LABELS.items()}


NAV_BREAKPOINT = 720  # px; below this the nav bar sits at the bottom, otherwise it floats on top


def nav_placement(width: int) -> str:
    return "top" if width >= NAV_BREAKPOINT else "bottom"


_ui_font, _mono_font = ui_font, mono_font


def arabic_font() -> str:
    return {"darwin": "Geeza Pro", "win32": "Segoe UI"}.get(sys.platform, "DejaVu Sans")


class Studio:
    def __init__(self, root: tk.Tk, initial_paths: list[str] | None = None):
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
        self.root.geometry("1280x800")
        self.root.minsize(1160, 720)
        self.root.configure(bg=BG)
        self._icon()
        self._build()
        self._bind_drop_handlers()
        self.data_dir = default_settings_path().parent
        if sys.platform == "darwin":  # Finder 'Open With' / drop on the Dock icon arrive as an Apple event, not argv
            self.root.createcommand("::tk::mac::OpenDocument", lambda *paths: self.open_paths(list(paths)))
        if initial_paths:
            self.open_paths(initial_paths)
        self._poll_inbox()
        self.root.after(100, self._drain_events)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._boot = updater.boot_state()
        if not os.environ.get("YASFORMA_DISABLE_UPDATE_CHECK"):
            self.root.after(1500, self._startup_update_tasks)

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
        style.configure("Y.Treeview", background=EDITOR_BG, fieldbackground=EDITOR_BG, foreground=TEXT, rowheight=32, borderwidth=0, bordercolor=EDITOR_BG, lightcolor=EDITOR_BG, darkcolor=EDITOR_BG, font=(ui, 9))
        style.configure("Y.Treeview.Heading", background=RAISED, foreground=SECONDARY, borderwidth=0, padding=(8, 6), font=(ui, 9, "bold"))
        style.map("Y.Treeview", background=[("selected", HOVER)], foreground=[("selected", TEXT)])
        style.configure("Y.TPanedwindow", background=BG)

        root_frame = tk.Frame(self.root, bg=BG, padx=40, pady=16)
        root_frame.pack(fill="both", expand=True)
        self.root_frame = root_frame

        # Floating glass pill: mark + name, then icon+label tabs (YasMemora). Top centre on desktop, bottom on narrow windows.
        self.nav = RoundBox(root_frame, radius=28, fill=SURFACE, outline=BORDER, pad=(16, 8), fit=True)
        nav_in = self.nav.inner
        self.nav_mark = self._draw_jasmine_mark(nav_in)
        self.nav_mark.configure(bg=SURFACE)
        self.nav_mark.pack(side="left", padx=(0, 10))
        tk.Label(nav_in, text="YasForma", bg=SURFACE, fg=TEXT, font=(ui, 14)).pack(side="left", padx=(0, 20))
        self.nav_tabs = {}
        for name, icon in (("Convert", "convert"), ("Preview", "doc")):
            btn = PillButton(nav_in, name, command=lambda n=name: self._select_nav(n), icon=icon, variant="tab", bg=SURFACE, height=36)
            btn.pack(side="left", padx=2)
            self.nav_tabs[name] = btn
        self.nav_side = ""
        self.root.bind("<Configure>", self._place_nav, add="+")

        header = tk.Frame(root_frame, bg=BG)
        header.pack(fill="x", pady=(16, 12))
        title_row = tk.Frame(header, bg=BG)
        title_row.pack(fill="x")
        tk.Label(title_row, text="Convert documents", bg=BG, fg=TEXT, font=(ui, 32)).pack(side="left")
        PillButton(title_row, "Updates", command=self._check_updates, icon="download", bg=BG).pack(side="right", anchor="s", pady=(0, 4))
        PillButton(title_row, "Rate", command=lambda: RatingDialog(self), bg=BG).pack(side="right", anchor="s", pady=(0, 4), padx=(0, 8))
        tk.Label(header, text=f"Local conversion with MarkItDown {installed_engine_version()}. Your files never leave this device.",
                 bg=BG, fg=MUTED, font=(ui, 13)).pack(anchor="w", pady=(4, 0))

        self.panes = panes = tk.PanedWindow(root_frame, orient="horizontal", bg=BG, bd=0, sashwidth=16, sashrelief="flat", opaqueresize=True)
        panes.pack(fill="both", expand=True)

        left_card = RoundBox(panes, pad=(24, 16))
        right_card = RoundBox(panes, pad=(24, 16))
        left, right = left_card.inner, right_card.inner
        # Pane floors keep every toolbar button readable at the smallest window size.
        panes.add(left_card, minsize=640, stretch="always", width=680)
        panes.add(right_card, minsize=420, stretch="always")

        self._place_nav()
        self._select_nav("Convert", focus=False)
        actions = tk.Frame(left, bg=SURFACE)
        actions.pack(fill="x", pady=(0, 12))
        for label, icon, cmd in (("Add files", "plus", self._select_files), ("Add folder", "folder", self._select_folder),
                                 ("Remove", "minus", self._remove_selected), ("Clear done", "check", self._clear_done), ("Clear", "x", self._clear)):
            PillButton(actions, label, command=cmd, icon=icon, height=36).pack(side="left", padx=(0, 8))

        table_card = RoundBox(left, radius=INNER_RADIUS, fill=EDITOR_BG, outline=BORDER, bg=SURFACE, pad=(4, 4))
        table_card.pack(fill="both", expand=True)
        columns = ("name", "type", "status", "location")
        self.table = ttk.Treeview(table_card.inner, columns=columns, show="headings", style="Y.Treeview", height=2)
        for key, heading, width in [
            ("name", "Name", 180),
            ("type", "Kind", 64),
            ("status", "Status", 92),
            ("location", "Folder", 220),
        ]:
            self.table.heading(key, text=heading, anchor="w")
            self.table.column(key, width=width, minwidth=56, stretch=key == "location", anchor="w")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self._on_select_row)

        outrow = tk.Frame(left, bg=SURFACE)
        outrow.pack(fill="x", pady=(12, 8))
        tk.Label(outrow, text="Output", bg=SURFACE, fg=SECONDARY, font=(ui, 11)).pack(side="left", padx=(0, 12))
        PillButton(outrow, "Browse", command=self._browse_output, icon="folder", height=36).pack(side="right")
        out_box = RoundBox(outrow, radius=18, fill=RAISED, outline=BORDER, bg=SURFACE, pad=(14, 6))
        out_box.configure(height=36)
        out_box.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Entry(out_box.inner, textvariable=self.output, bg=RAISED, fg=TEXT, insertbackground=TEXT, relief="flat",
                 highlightthickness=0, font=(ui, 11)).pack(fill="x", expand=True)

        toggles = tk.Frame(left, bg=SURFACE)
        toggles.pack(fill="x", pady=(0, 12))
        tk.Label(toggles, text="Existing files", bg=SURFACE, fg=SECONDARY, font=(ui, 11)).pack(side="left", padx=(0, 12))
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
        status_row = tk.Frame(left, bg=SURFACE)
        status_row.pack(fill="x", pady=(0, 12))
        tk.Label(status_row, textvariable=self.status, bg=SURFACE, fg=MUTED, font=(ui, 10)).pack(side="left")
        tk.Label(status_row, textvariable=self.counter, bg=SURFACE, fg=MUTED, font=(ui, 10)).pack(side="right")

        control = tk.Frame(left, bg=SURFACE)
        control.pack(fill="x", pady=(0, 12))
        self.convert_button = PillButton(control, "Convert to Markdown", command=self._start, icon="convert", variant="accent")
        self.convert_button.pack(side="left", padx=(0, 8))
        self.retry_button = PillButton(control, "Retry failed", command=self._retry_failed, icon="retry")
        self.retry_button.pack(side="left", padx=(0, 8))
        self.retry_button.configure(state="disabled")
        self.cancel_button = PillButton(control, "Cancel", command=self.cancel.set, icon="x")
        self.cancel_button.pack(side="left", padx=(0, 8))
        self.cancel_button.configure(state="disabled")
        PillButton(control, "Open output", command=self._open_output, icon="folder").pack(side="left")

        log_card = RoundBox(left, radius=INNER_RADIUS, fill=EDITOR_BG, outline=BORDER, bg=SURFACE, pad=(12, 8))
        log_card.pack(fill="both", expand=False)
        log_card.configure(height=72)
        log_card.pack_propagate(False)
        self.log = tk.Text(log_card.inner, height=3, bg=EDITOR_BG, fg=SECONDARY, insertbackground=TEXT, relief="flat",
                           highlightthickness=0, font=(mono, 9), wrap="word", padx=0, pady=0)
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")
        # Re-pack bottom-up so a short window squeezes the queue table, never the controls and log.
        for w in (log_card, control, status_row, self.progress, toggles, outrow):
            info = w.pack_info()
            w.pack_forget()
            w.pack(side="bottom", fill=info["fill"], expand=info["expand"], pady=info["pady"])
        table_card.pack_forget()
        table_card.pack(fill="both", expand=True)
        self._log("Ready. Add files or a folder to begin.")

        preview_bar = tk.Frame(right, bg=SURFACE)
        preview_bar.pack(fill="x", pady=(0, 16))
        tk.Label(preview_bar, textvariable=self.preview_title, bg=SURFACE, fg=TEXT, font=(ui, 16)).pack(anchor="w", pady=(0, 12))
        preview_actions = tk.Frame(preview_bar, bg=SURFACE)
        preview_actions.pack(fill="x")
        for label, icon, cmd in (("Summarize", "sparkle", self._summarize_preview), ("Copy", "copy", self._copy_preview)):
            PillButton(preview_actions, label, command=cmd, icon=icon, height=36).pack(side="left", padx=(0, 8))
        self.save_preview_btn = PillButton(preview_actions, "Save edits", command=self._save_preview, icon="save", height=36)
        self.save_preview_btn.pack(side="left")
        self.save_preview_btn.configure(state="disabled")

        editor_card = RoundBox(right, radius=INNER_RADIUS, fill=EDITOR_BG, outline=BORDER, bg=SURFACE, pad=(16, 12))
        editor_card.pack(fill="both", expand=True)
        self.editor = tk.Text(editor_card.inner, bg=EDITOR_BG, fg=TEXT, insertbackground=TEXT, relief="flat", highlightthickness=0,
                              font=(mono, 11), wrap="word", padx=0, pady=0, spacing3=4)
        self.editor.tag_configure("arabic", justify="right", font=(arabic_font(), 13))
        self.editor.pack(fill="both", expand=True)
        self.editor.insert("1.0", "Converted Markdown will appear here for review and editing.\n\nOriginal source files are never modified.")

    def _place_nav(self, _event: object = None) -> None:
        side = nav_placement(self.root.winfo_width())
        if side == self.nav_side:
            return
        self.nav_side = side
        self.nav.pack_forget()
        # Re-anchor against the heading so the pill lands first (top) or last (bottom).
        self.nav.pack(side=side, **({"before": self.root_frame.winfo_children()[1]} if side == "top" else {"pady": (16, 0)}))

    def _select_nav(self, name: str, focus: bool = True) -> None:
        for key, btn in self.nav_tabs.items():
            btn.set_active(key == name)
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
        for n, line in enumerate(content.splitlines(), 1):
            if has_arabic(line):
                self.editor.tag_add("arabic", f"{n}.0", f"{n}.end")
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

    def open_paths(self, raw_paths: list[str]) -> None:
        """Files handed over by the OS (argv, Apple event, second launch). Validated; queued, never executed."""
        good, problems = [], []
        for raw in raw_paths:
            path, why = openwith.accept_path(raw)
            (good.append(path) if path else problems.append(why))
        if self.busy and good:
            problems.append("A conversion is running; open the file again when it finishes")
            good = []
        if good:
            self.add_sources(good)
            self._select_nav("Convert", focus=False)
        if problems:
            self.status.set(problems[0])
            self._log("; ".join(problems))
        elif good:
            self.status.set(f"Opened {len(good)} item(s) from the system; press Convert")
        self.root.deiconify()
        self.root.lift()

    def _poll_inbox(self) -> None:
        """Heartbeat tells later launches to forward their files here instead of starting another window."""
        try:
            openwith.heartbeat(self.data_dir)
            raw = openwith.drain(self.data_dir)
            if raw:
                self.open_paths(raw)
        except OSError:
            pass
        if self.root.winfo_exists():
            self.root.after(500, self._poll_inbox)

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
                    if converted and rating.should_prompt(self.settings):
                        self.settings["rating_prompted"] = VERSION  # once per version, even if dismissed
                        self._persist_settings()
                        self.root.after(800, lambda: RatingDialog(self, prompt=True))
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
                elif kind == "update_result":
                    result, manual, token, then = payload
                    if result.status != "offline":
                        self.settings["update_last_check"] = time.time()
                        self._persist_settings()
                    if then:
                        then(result)
                    if updater.worth_proposing(result, self.settings, manual):
                        UpdatePrompt(self, result, token)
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
        UpdatesDialog(self)

    def _startup_update_tasks(self) -> None:
        if self._boot == "rollback_offer" and messagebox.askyesno(
                "Update", "YasForma did not start cleanly after the last update.\n\nRestore your settings from the backup made before updating?"):
            updater.rollback_data()
            self.settings = load_settings()
        self.root.after(3000, updater.mark_started_ok if self._boot != "rollback_offer" else (lambda: None))
        if updater.should_check(self.settings):
            self.run_update_check(manual=False)

    def run_update_check(self, manual: bool, then=None) -> None:
        """Background GitHub check; results come back through the event queue. Auto checks are silent on failure."""
        token, beta = updater.get_token(), self.settings["update_beta"]
        def work() -> None:
            self.events.put(("update_result", (updater.check_latest(token, beta), manual, token, then)))
        threading.Thread(target=work, daemon=True).start()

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
    parser.add_argument("paths", nargs="*", help="Documents opened from the operating system ('Open with')")
    args, _unknown = parser.parse_known_args()  # tolerate OS-added flags such as macOS -psn_*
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
    paths = [os.path.abspath(p) for p in ([args.convert] if args.convert else []) + args.paths]
    if paths and not os.environ.get("YASFORMA_NO_FORWARD") and openwith.forward(paths, default_settings_path().parent):
        return  # an instance is already running and will open them
    root = tk.Tk()
    Studio(root, paths)
    root.mainloop()
