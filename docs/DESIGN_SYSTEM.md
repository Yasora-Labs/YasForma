# Design system pin

`Yasora-Labs/Yasora-Design-System` **v0.4.0**, commit `f49689c` (Midnight base, per-product accent; YasForma accent blue). Visual language follows YasMemora (read-only reference): floating glass pill nav (top ≥720px desktop / ≥600dp Android, bottom below), 32px page heading, 28px bordered cards, outlined 14px controls, accent only for the primary action and selection. DS v0.5.0 (28px card, 14px control, 56px nav, lilac default accent) is not published yet; radii are already aligned, YasForma keeps its blue accent.

| Token | Desktop and Android (dark) |
|---|---|
| bg / surface / raised | `#0E0E16` / `#15151F` / `#1E1E2B` |
| border / strong | `#2B2B3B` / `#3A3A4E` |
| text / secondary / muted | `#F2F2F7` / `#C0C0CE` / `#9393A6` |
| accent (ink) | `#7DB4EE` (`#14141C`) |

Tk has no blur or translucency, so glass is the opaque surface colour; surfaces are canvas polygons (`src/yasforma/widgets.py`). Contrast is checked by `tests/test_design_tokens.py`; widgets by `tests/test_widgets.py`. Arabic-script lines in the preview use a shaping-capable font and right alignment on desktop; Android uses first-strong text direction.
