"""Jasmine Glass dialogs for the in-app updater: update proposal and Updates settings."""
from __future__ import annotations
import queue
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from . import VERSION, updater
from .widgets import (BG, BORDER_STRONG, CARD_RADIUS, EDITOR_BG, INNER_RADIUS, MUTED, ACCENT, RAISED, SECONDARY, SURFACE, TEXT,
                      PillButton, RoundBox, ui_font)


class _Glass(tk.Toplevel):
    """Floating rounded card on the Midnight background; `body` is the content frame."""

    def __init__(self, root: tk.Misc, title: str):
        super().__init__(root)
        self.title(title)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(root)
        card = RoundBox(self, radius=CARD_RADIUS, fill=SURFACE, bg=BG, pad=(28, 24), fit=True)
        card.pack(padx=16, pady=16)
        self.body = card.inner
        self.bind("<Escape>", lambda _e: self.destroy())
        self.ui = ui_font()

    def label(self, text: str, size: int = 12, fg: str = SECONDARY, **kw) -> tk.Label:
        return tk.Label(self.body, text=text, bg=SURFACE, fg=fg, font=(self.ui, size), anchor="w", justify="left", **kw)


class UpdatePrompt(_Glass):
    """current -> new, release notes, Update now / Later / Skip this version."""

    def __init__(self, studio, result: updater.CheckResult, token: str | None):
        super().__init__(studio.root, "Update available")
        self.studio, self.result, self.token = studio, result, token
        self.events: queue.Queue = queue.Queue()
        self.label("Update available", 24, TEXT).pack(anchor="w")
        self.label(f"{VERSION}  →  {result.version}", 14, ACCENT).pack(anchor="w", pady=(4, 12))
        notes = RoundBox(self.body, radius=INNER_RADIUS, fill=EDITOR_BG, bg=SURFACE, pad=(14, 10))
        notes.configure(width=520, height=170)
        notes.pack(pady=(0, 12))
        text = tk.Text(notes.inner, bg=EDITOR_BG, fg=SECONDARY, relief="flat", highlightthickness=0, wrap="word",
                       font=(self.ui, 11), height=8, width=60)
        text.insert("1.0", result.notes.strip() or "No release notes.")
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)
        self.status = tk.StringVar(value="Your documents and settings are kept. A backup of your settings is made first.")
        tk.Label(self.body, textvariable=self.status, bg=SURFACE, fg=MUTED, font=(self.ui, 10), wraplength=520, justify="left",
                 anchor="w").pack(fill="x")
        self.bar = ttk.Progressbar(self.body, style="Y.Horizontal.TProgressbar", mode="determinate")
        self.bar.pack(fill="x", pady=(8, 16))
        row = tk.Frame(self.body, bg=SURFACE)
        row.pack(fill="x")
        self.now = PillButton(row, "Update now", self._start, icon="download", variant="accent")
        self.now.pack(side="left", padx=(0, 8))
        self.later = PillButton(row, "Later", self.destroy)
        self.later.pack(side="left", padx=(0, 8))
        self.skip = PillButton(row, "Skip this version", self._skip)
        self.skip.pack(side="left")
        self.after(100, self._poll)
        self.now.focus_set()

    def _skip(self) -> None:
        self.studio.settings["update_skipped"] = self.result.version
        self.studio._persist_settings()
        self.destroy()

    def _start(self) -> None:
        for b in (self.now, self.skip):
            b.configure(state="disabled")
        self.status.set("Downloading and verifying...")
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self) -> None:
        try:
            tmp = Path(tempfile.mkdtemp(prefix="yasforma-update-"))
            path = updater.fetch_verified(self.result, tmp, self.token, progress=lambda d, t: self.events.put(("progress", (d, t))))
            updater.backup_data(self.result.version)
            updater.open_installer(path)
            self.events.put(("done", path.name))
        except Exception as exc:  # noqa: BLE001 - shown to the user, nothing was installed
            self.events.put(("error", str(exc)))

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "progress" and payload[1]:
                    self.bar.configure(value=100 * payload[0] / payload[1])
                elif kind == "done":
                    self.bar.configure(value=100)
                    self.status.set(f"Verified {payload}. The installer is open: drag YasForma to Applications, then restart.")
                    self.later.configure(text="Close")
                elif kind == "error":
                    self.status.set(f"Update stopped, nothing was changed: {payload}")
                    self.now.configure(state="normal"); self.skip.configure(state="normal")
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._poll)


class UpdatesDialog(_Glass):
    """Settings/About: auto-check toggle, beta channel, optional token, manual check."""

    def __init__(self, studio):
        super().__init__(studio.root, "Updates")
        self.studio = studio
        s = studio.settings
        self.label("Updates", 24, TEXT).pack(anchor="w")
        self.label(f"YasForma {VERSION} · releases from github.com/{updater.REPO}", 11, MUTED).pack(anchor="w", pady=(4, 16))
        self.auto = tk.BooleanVar(value=s["update_auto_check"])
        self.beta = tk.BooleanVar(value=s["update_beta"])
        for text, var in (("Check for updates automatically (at most once a day)", self.auto), ("Include beta releases", self.beta)):
            tk.Checkbutton(self.body, text=text, variable=var, command=self._save, bg=SURFACE, fg=TEXT, selectcolor=RAISED,
                           activebackground=SURFACE, activeforeground=TEXT, highlightthickness=0, bd=0, font=(self.ui, 12),
                           anchor="w").pack(fill="x", pady=2)
        self.label("Access token for private repositories (read-only, optional)", 11, MUTED).pack(anchor="w", pady=(16, 6))
        box = RoundBox(self.body, radius=18, fill=RAISED, bg=SURFACE, pad=(14, 6))
        box.configure(width=520, height=36)
        box.pack(fill="x")
        self.token = tk.StringVar(value="•" * 8 if updater.get_token() else "")
        entry = tk.Entry(box.inner, textvariable=self.token, show="•", bg=RAISED, fg=TEXT, insertbackground=TEXT, relief="flat",
                         highlightthickness=0, font=(self.ui, 11))
        entry.pack(fill="x", expand=True)
        self.status = tk.StringVar(value="")
        tk.Label(self.body, textvariable=self.status, bg=SURFACE, fg=SECONDARY, font=(self.ui, 11), wraplength=520, justify="left",
                 anchor="w").pack(fill="x", pady=(14, 14))
        row = tk.Frame(self.body, bg=SURFACE)
        row.pack(fill="x")
        self.check = PillButton(row, "Check now", self._check, icon="download", variant="accent")
        self.check.pack(side="left", padx=(0, 8))
        PillButton(row, "Save token", self._save_token, icon="save").pack(side="left", padx=(0, 8))
        PillButton(row, "Close", self.destroy).pack(side="left")

    def _save(self) -> None:
        self.studio.settings["update_auto_check"] = self.auto.get()
        self.studio.settings["update_beta"] = self.beta.get()
        self.studio._persist_settings()

    def _save_token(self) -> None:
        value = self.token.get()
        if value and set(value) != {"•"}:  # untouched placeholder keeps the stored token
            updater.set_token(value)
            self.status.set("Token saved in this user's secret store")
        elif not value:
            updater.clear_token()
            self.status.set("Token removed")

    def _check(self) -> None:
        self._save()
        self.status.set("Checking...")
        self.check.configure(state="disabled")
        self.studio.run_update_check(manual=True, then=self._show)

    def _show(self, result: updater.CheckResult) -> None:
        if not self.winfo_exists():
            return
        self.check.configure(state="normal")
        self.status.set(result.message or "Could not reach GitHub. Check your connection.")
