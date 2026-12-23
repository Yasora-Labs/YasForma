"""Jasmine Glass rating dialog: 1-5 stars stored locally, then optional 'Star us on GitHub' / 'Write a review' links."""
from __future__ import annotations
import tkinter as tk
import webbrowser

from . import VERSION, rating
from .update_ui import _Glass
from .widgets import ACCENT, MUTED, SURFACE, TEXT, PillButton

NAMES = ("", "Poor", "Fair", "Good", "Very good", "Excellent")


class RatingDialog(_Glass):
    """`prompt=True` is the once-per-version nudge (adds Not now / Don't ask again); False is Settings/About."""

    def __init__(self, studio, prompt: bool = False):
        super().__init__(studio.root, "Rate YasForma")
        self.studio, self.stars = studio, int(studio.settings.get("rating", 0))
        self.rtl = rating.is_rtl()
        side, anchor = ("right", "e") if self.rtl else ("left", "w")
        self.side = side
        self._head("Rate YasForma", 24, TEXT, anchor)
        self._head("Kept on this device only. Nothing is sent anywhere.", 11, MUTED, anchor).pack_configure(pady=(4, 16))
        # One focusable group: click a star, or press 1-5 / the arrow keys, Enter to confirm.
        self.group = tk.Frame(self.body, bg=SURFACE, highlightthickness=2, highlightbackground=SURFACE, highlightcolor=ACCENT,
                              takefocus=1)
        self.group.pack(anchor=anchor)
        self.buttons = []
        for i in range(1, 6):
            b = tk.Label(self.group, text="★", font=(self.ui, 30), bg=SURFACE, fg=MUTED, cursor="hand2", padx=4)
            b.pack(side=side)
            b.bind("<Button-1>", lambda _e, n=i: self.choose(n))
            self.buttons.append(b)
        self.group.bind("<Key>", self._key)
        self.group.bind("<FocusIn>", lambda _e: self.group.configure(highlightbackground=ACCENT))
        self.group.bind("<FocusOut>", lambda _e: self.group.configure(highlightbackground=SURFACE))
        self.caption = tk.StringVar()
        tk.Label(self.body, textvariable=self.caption, bg=SURFACE, fg=TEXT, font=(self.ui, 12), anchor=anchor,
                 justify="right" if self.rtl else "left", wraplength=420).pack(fill="x", pady=(8, 16))
        self.row = tk.Frame(self.body, bg=SURFACE)
        self.row.pack(fill="x")
        self.links = tk.Frame(self.body, bg=SURFACE)
        self._pill(self.links, "Star us on GitHub", self.star_page)
        self._pill(self.links, "Write a review", self.review_page)
        self.prompt = prompt
        if prompt:
            self._pill(self.row, "Not now", self.destroy)
            self._pill(self.row, "Don't ask again", self.never)
        else:
            self._pill(self.row, "Close", self.destroy)
        self._paint(self.stars)
        if self.stars:
            self.links.pack(fill="x", pady=(12, 0))
        self.group.focus_set()

    def _head(self, text, size, fg, anchor) -> tk.Label:
        lab = tk.Label(self.body, text=text, bg=SURFACE, fg=fg, font=(self.ui, size), anchor=anchor,
                       justify="right" if self.rtl else "left")
        lab.pack(fill="x")
        return lab

    def _pill(self, parent, text, cmd, icon=None) -> None:
        PillButton(parent, text, cmd, icon=icon).pack(side=self.side, padx=(0, 8) if not self.rtl else (8, 0))

    def _paint(self, n: int) -> None:
        for i, b in enumerate(self.buttons, 1):
            b.configure(fg=ACCENT if i <= n else MUTED)
        self.caption.set(f"{n} of 5 — {NAMES[n]}" if n else "Choose 1 to 5 stars (keys 1–5 or the arrow keys)")

    def _key(self, event: tk.Event) -> None:
        step = {"Right": 1, "Left": -1}.get(event.keysym, 0) * (-1 if self.rtl else 1)
        if event.char in "12345" and event.char:
            self.choose(int(event.char))
        elif step:
            self.choose(min(5, max(1, (self.stars or 0) + step)))

    def choose(self, n: int) -> None:
        self.stars = n
        self.studio.settings["rating"] = n
        self.studio.settings["rating_prompted"] = VERSION
        self.studio._persist_settings()
        self._paint(n)
        self.links.pack(fill="x", pady=(12, 0))

    def never(self) -> None:
        self.studio.settings["rating_never"] = True
        self.studio._persist_settings()
        self.destroy()

    def star_page(self) -> None:
        webbrowser.open(rating.REPO_URL)

    def review_page(self) -> None:
        webbrowser.open(rating.review_url(self.stars))
