"""Drive the real Tk window with synthetic samples and capture real-window screenshots (macOS).

Usage: python scripts/walkthrough_desktop.py OUT_DIR   (uses an isolated HOME; never touches user settings)
"""
from __future__ import annotations
import os, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
home = Path(tempfile.mkdtemp(prefix="yasforma-wt-"))
os.environ["HOME"] = str(home); os.environ["YASFORMA_DISABLE_UPDATE_CHECK"] = "1"
sys.path[:0] = [str(root / "src"), str(root / "tests")]
import tkinter as tk
from yasforma import app
import fixtures

samples = home / "samples"; fixtures.make(samples)
(samples / "persian.txt").write_text("سلام دنیا\nاین یک متن آزمایشی فارسی است — YasForma ۱۲۳\n", encoding="utf-8")
(samples / "persian.html").write_text("<html dir='rtl'><body><h1>عنوان سند</h1><p>پاراگراف فارسی با <b>متن پررنگ</b>.</p></body></html>", encoding="utf-8")
for bad in ("malformed.docx", "malformed.pdf"): (samples / bad).unlink()  # failure flow shown separately

r = tk.Tk(); studio = app.Studio(r); studio.output.set(str(home / "Documents" / "YasForma"))
r.geometry("1280x800+20+20"); r.update(); r.lift(); r.focus_force()
subprocess.run(["osascript", "-e", f'tell application "System Events" to set frontmost of (first process whose unix id is {os.getpid()}) to true'])

def pump(ms=400):
    end = r.tk.call("clock", "milliseconds") + ms
    while r.tk.call("clock", "milliseconds") < end:
        r.update(); r.after(20)

winid = home / "winid"
subprocess.run(["swiftc", "-O", str(root / "scripts" / "winid.swift"), "-o", str(winid)], check=True)

def shot(name):
    # Capture by window id so occluding windows can never leak into the image.
    wid = ""
    for _ in range(10):
        pump(); r.deiconify(); r.lift(); r.focus_force()
        wid = subprocess.check_output([str(winid), str(os.getpid())], text=True).strip()
        if wid: break
    subprocess.run(["screencapture", "-x", "-o", "-l", wid, str(out / name)], check=True)

shot("desktop-01-empty.png")
studio.add_sources([samples]); shot("desktop-02-queue-loaded.png")
studio._start()
while studio.busy or not studio.events.empty(): pump(200)
pump(600)
studio.table.selection_set(studio.table.get_children()[0]); studio._on_select_row(); shot("desktop-03-converted-preview.png")
studio._load_preview(next(p for p in (home / "Documents" / "YasForma").rglob("persian.html.md")))
shot("desktop-04-rtl-persian-preview.png")
studio._select_nav("Preview"); shot("desktop-05-preview-tab.png")
from yasforma import updater
from yasforma.update_ui import UpdatePrompt, UpdatesDialog
d = UpdatesDialog(studio); d.status.set(updater.PRIVATE_MESSAGE); d.geometry("+300+160"); shot("desktop-06-updates-settings-private-repo.png"); d.destroy()
d = UpdatePrompt(studio, updater.CheckResult("available", "0.5.0", "- Lilac accent and pill navigation\n- Faster folder conversion\n- Fixes for Persian text preview", {}), None)
d.geometry("+300+120"); shot("desktop-07-update-available-dialog.png"); d.destroy()
r.destroy()
print("OK", out)
