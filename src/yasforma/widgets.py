"""YasMemora-style Tk widgets: rounded hairline cards, floating pill nav, outlined pill buttons.

Tk has no rounded frames or blur, so surfaces are canvas polygons on a flat Midnight ramp.
"""
from __future__ import annotations
import sys
import tkinter as tk
from tkinter import font as tkfont

# Yasora Design System v0.4.0 Midnight neutrals (navy-grey, as in YasMemora); accent = DS v0.5.0 lilac (DS commit 169a708)
BG = "#0E0E16"
SURFACE = "#15151F"
RAISED = "#1E1E2B"
BORDER = "#2B2B3B"
BORDER_STRONG = "#3A3A4E"
TEXT = "#F2F2F7"
SECONDARY = "#C0C0CE"
MUTED = "#9393A6"
ACCENT = "#BDB4EA"  # dark; light theme is #5B4BC4 (ACCENT_LIGHT)
ACCENT_LIGHT = "#5B4BC4"
ACCENT_HOVER = "#CDC6F0"
ACCENT_TEXT = "#1B1B1A"
HOVER = "#262636"
EDITOR_BG = "#0B0B12"
CARD_RADIUS = 28  # DS v0.5.0 radius.card
CONTROL_RADIUS = 14  # DS v0.5.0 radius.control (outlined rounded rectangle)
INNER_RADIUS = 16


def ui_font() -> str:
    return {"darwin": "SF Pro Text", "win32": "Segoe UI"}.get(sys.platform, "DejaVu Sans")


def mono_font() -> str:
    return {"darwin": "Menlo", "win32": "Consolas"}.get(sys.platform, "DejaVu Sans Mono")


def round_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r,
            x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]


class RoundBox(tk.Canvas):
    """Rounded hairline surface; put children in `.inner`. fit=True shrinks to its content (pill)."""

    def __init__(self, parent, radius=CARD_RADIUS, fill=SURFACE, outline=BORDER, bg=BG, pad=(24, 20), fit=False):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0)
        self.radius, self.fill, self.outline, self.pad, self.fit = radius, fill, outline, pad, fit
        self.inner = tk.Frame(self, bg=fill)
        self._win = self.create_window(pad[0], pad[1], window=self.inner, anchor="nw")
        self.bind("<Configure>", self._draw)
        if fit:
            self.inner.bind("<Configure>", lambda e: self.configure(width=e.width + 2 * pad[0], height=e.height + 2 * pad[1]))

    def _draw(self, _event: object = None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("bg")
        self.create_polygon(round_points(1, 1, w - 1, h - 1, min(self.radius, h // 2)), smooth=True, fill=self.fill,
                            outline=self.outline, width=1, tags="bg")
        self.tag_lower("bg")
        if not self.fit:
            self.itemconfigure(self._win, width=max(1, w - 2 * self.pad[0]), height=max(1, h - 2 * self.pad[1]))


# 16x16 line icons (polylines), one stroke width everywhere
ICONS = {
    "plus": [(8, 3, 8, 13), (3, 8, 13, 8)],
    "folder": [(2, 4, 6, 4, 8, 6, 14, 6, 14, 13, 2, 13, 2, 4)],
    "minus": [(3, 8, 13, 8)],
    "x": [(4, 4, 12, 12), (12, 4, 4, 12)],
    "check": [(3, 8, 7, 12, 13, 4)],
    "copy": [(6, 6, 13, 6, 13, 13, 6, 13, 6, 6), (3, 10, 3, 3, 10, 3)],
    "save": [(3, 3, 11, 3, 13, 5, 13, 13, 3, 13, 3, 3), (5, 13, 5, 9, 11, 9, 11, 13)],
    "convert": [(2, 8, 13, 8), (9, 4, 13, 8, 9, 12)],
    "doc": [(4, 2, 10, 2, 12, 4, 12, 14, 4, 14, 4, 2), (6, 7, 10, 7), (6, 10, 10, 10)],
    "download": [(8, 2, 8, 11), (4, 7, 8, 11, 12, 7), (3, 14, 13, 14)],
    "retry": [(13, 3, 13, 7, 9, 7), (12, 10, 10, 13, 6, 13, 3, 10, 3, 6, 5, 3, 9, 3, 12, 6)],
    "sparkle": [(8, 2, 9, 7, 14, 8, 9, 9, 8, 14, 7, 9, 2, 8, 7, 7, 8, 2)],
}


class PillButton(tk.Canvas):
    """Outlined (or accent-filled) pill with optional line icon; ttk-like configure(state=...)."""

    def __init__(self, parent, text, command=None, icon=None, variant="outline", bg=SURFACE, height=40):
        self._font = tkfont.Font(family=ui_font(), size=11)
        self.text, self.command, self.icon, self.variant, self.pill_bg = text, command, icon, variant, bg
        self._state, self._hover, self._focus, self.active = "normal", False, False, False
        icon_w = 24 if icon else 0
        super().__init__(parent, width=self._font.measure(text) + icon_w + 32, height=height, bg=bg,
                         highlightthickness=0, bd=0, takefocus=1, cursor="arrow")
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._set(hover=True))
        self.bind("<Leave>", lambda _e: self._set(hover=False))
        self.bind("<FocusIn>", lambda _e: self._set(focus=True))
        self.bind("<FocusOut>", lambda _e: self._set(focus=False))
        self.bind("<ButtonRelease-1>", lambda e: self.invoke() if 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height() else None)
        for key in ("<Return>", "<space>"):
            self.bind(key, lambda _e: self.invoke())

    def _set(self, **kw) -> None:
        self._hover = kw.get("hover", self._hover)
        self._focus = kw.get("focus", self._focus)
        self._draw()

    def configure(self, cnf=None, **kw):  # noqa: D102 - ttk-compatible state switch
        if "state" in kw:
            self._state = kw.pop("state")
            self.after_idle(self._draw)
        if cnf or kw:
            return super().configure(cnf, **kw)
    config = configure

    def set_active(self, active: bool) -> None:
        self.active = active
        self._draw()

    def invoke(self) -> None:
        if self._state != "disabled" and self.command:
            self.command()

    def _colors(self) -> tuple[str, str, str]:
        """fill, outline, text"""
        off = self._state == "disabled"
        if self.variant == "accent":
            return (BORDER, BORDER, MUTED) if off else ((ACCENT_HOVER if self._hover else ACCENT), ACCENT, ACCENT_TEXT)
        if self.variant == "tab":
            fill = RAISED if self.active else self.pill_bg
            return fill, (BORDER_STRONG if self.active else fill), (TEXT if self.active or self._hover else SECONDARY)
        if off:
            return self.pill_bg, BORDER, MUTED
        return (HOVER if self._hover else self.pill_bg), BORDER_STRONG, TEXT

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4:
            return
        fill, outline, fg = self._colors()
        self.delete("all")
        self.create_polygon(round_points(1, 1, w - 1, h - 1, h / 2 if self.variant == "tab" else CONTROL_RADIUS), smooth=True, fill=fill,
                            outline=ACCENT if self._focus and self.variant != "accent" else outline, width=1)
        text_w = self._font.measure(self.text)
        x = (w - text_w - (24 if self.icon else 0)) / 2
        if self.icon:
            ox, oy = x, (h - 16) / 2
            for line in ICONS[self.icon]:
                self.create_line(*[v + (ox if i % 2 == 0 else oy) for i, v in enumerate(line)], fill=fg, width=1.5,
                                 capstyle="round", joinstyle="round")
            x += 24
        self.create_text(x, h / 2, text=self.text, fill=fg, font=self._font, anchor="w")


def has_arabic(text: str) -> bool:
    return any("֐" <= c <= "ࣿ" or "יִ" <= c <= "ﻼ" for c in text)
