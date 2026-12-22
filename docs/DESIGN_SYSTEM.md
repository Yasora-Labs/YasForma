# Design system pin

`Yasora-Labs/Yasora-Design-System` **v0.4.0**, commit `f49689c` (YasMemora app Midnight glass base, per-product accent; YasForma accent blue).

| Token | Desktop (dark) | Android (light) |
|---|---|---|
| bg / surface / raised | `#070707` / `#0F0F0F` / `#1D1D1D` | `#FFFFFF` / `#F6F6F5` / `#FFFFFF` |
| text / secondary / muted | `#F5F5F5` / `#C7C7C7` / `#989898` | `#1B1B1A` / `#484846` / `#6B6B68` |
| accent | `#7DB4EE` (ink `#1B1B1A`) | `#1F5FA8` (ink `#FFFFFF`) |

Contrast is checked by `tests/test_design_tokens.py`. Native token mapping only; no WebView and no CSS overrides, so `lint-overrides` does not apply.
