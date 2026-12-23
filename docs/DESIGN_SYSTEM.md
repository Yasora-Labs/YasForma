# Design system pin

`Yasora-Labs/Yasora-Design-System` **v0.4.0**, commit `f49689c` (Midnight base, per-product accent; YasForma accent blue). Visual language follows YasMemora (read-only reference): floating glass pill nav (top ≥720px desktop / ≥600dp Android, bottom below), 32px page heading, 28px bordered cards, outlined 14px controls, accent only for the primary action and selection. Accent (owner decision): DS v0.5.0 lilac, from local DS commit `169a708` (branch `feat/v0.5.0-memora-pill-nav`, unpublished and untagged): dark `#bdb4ea` on ink `#1b1b1a`, light `#5b4bc4` on `#ffffff`. Radii (28px card, 14px control) already match v0.5.0. The app icon (gold centre) never used the old blue, so it is unchanged.

| Token | Desktop and Android (dark) |
|---|---|
| bg / surface / raised | `#0E0E16` / `#15151F` / `#1E1E2B` |
| border / strong | `#2B2B3B` / `#3A3A4E` |
| text / secondary / muted | `#F2F2F7` / `#C0C0CE` / `#9393A6` |
| accent dark (ink) | `#BDB4EA` (`#1B1B1A`) |
| accent light (ink) | `#5B4BC4` (`#FFFFFF`) |

Tk has no blur or translucency, so glass is the opaque surface colour; surfaces are canvas polygons (`src/yasforma/widgets.py`). Contrast is checked by `tests/test_design_tokens.py`; widgets by `tests/test_widgets.py`. Arabic-script lines in the preview use a shaping-capable font and right alignment on desktop; Android uses first-strong text direction.
