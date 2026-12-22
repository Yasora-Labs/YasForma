# Design system pin

`Yasora-Labs/Yasora-Design-System` **v0.2.0**, commit `120553b` (Optical Glass base, per-product accent; YasForma accent blue).

| Token | Desktop (dark) | Android (light) |
|---|---|---|
| bg / surface / raised | `#1B1A27` / `#222132` / `#2B2A3E` | `#F3F0FA` / `#FAF8FF` / `#FFFFFF` |
| text / secondary / muted | `#F4F1FB` / `#BDB8D2` / `#9D98B4` | `#1B1A27` / `#4A4660` / `#5F5A78` |
| accent | `#7DB4EE` (ink `#1B1A27`) | `#1F5FA8` (ink `#FFFFFF`) |

Contrast is checked by `tests/test_design_tokens.py`. Native token mapping only; no WebView and no CSS overrides, so `lint-overrides` does not apply.
