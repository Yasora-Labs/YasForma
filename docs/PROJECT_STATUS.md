# Project Status — 2026-12-22

- **Product:** Yasora Markdown Studio (`0.4.0-alpha`; proposed rebrand: **YasForma**, pending name/trademark availability confirmation).
- **Canonical repository:** `https://github.com/Yasora-Labs/YasForma` (do not force-push; proposed rebrand pending trademark check).
- **Desktop engine:** Microsoft MarkItDown `0.1.9` (local-first, offline conversion).
- **Android engine:** Independent offline Java converter (TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX, XLSX; no PDF/OCR).

## Completed Milestones

- **Stage 1 (Verified):**
  - Upgrade plan folded into `docs/` (`ROADMAP.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `SECURITY.md`, `TOOLCHAIN.md`).
  - Shared jasmine Glass UI and `unslop` pass applied to desktop and Android interfaces, plus desktop Markdown preview/editor pane.
  - Android `DocumentConverter.java` XML parser compatibility fixed for Android SDK 35; `:app:testDebugUnitTest` and `:app:assembleDebug` passing.
  - macOS `arm64` frozen `.app` and `.dmg` built and verified against all 5 conversion smoke tests (`.html`, `.docx`, `.pptx`, `.xlsx`, `.pdf`).
- **Stage 2 & 3 (Verified locally):**
  - Batch queue management (per-file status, remove, clear completed, retry failed) and graceful drag-and-drop / macOS OpenDocument support.
  - Transitive license inventory (`docs/LICENSES_INVENTORY.md`), `speech_recognition/flac-mac` PyInstaller exclusion, and optional engine evaluation (`docs/OPTIONAL_ENGINES.md`).
  - Strictly opt-in local-only Ollama connector (`src/yasora_studio/ollama.py`, disabled by default) and upgraded GitHub Actions CI (`verify` + native release matrix) + Linux AppImage spec.
- **P1 Product Completion Audit & Platform Matrix (Verified locally):**
  - Per-user settings persistence (`src/yasora_studio/settings.py`: output folder, collision policy, theme, Ollama opt-in), explicit output collision policy (`skip`, `suffix`, `overwrite`), folder-row failure preservation for `Retry failed`, and `Yasora-Labs/YasForma` update-check URLs.
  - 12/12 Python unit tests passing (`tests/test_core.py`) and 3/3 Android unit tests passing (`:app:testDebugUnitTest`).
  - Separate Desktop vs Android format compatibility, iOS/web feasibility, and full Platform Acceptance Matrix documented in `docs/PLATFORM_MATRIX.md`.
- **Cross-Platform CI Verification & Packaging (Verified in CI run `51043068291` at `9b6c250`):**
  - Fixed `setup-android@v3` deprecated `tools` package failure (`41efaec`), Windows `Path` separator test assertion in `tests/test_core.py` (`5cb922a`), and macOS `x86_64` frozen PDF `MissingDependencyException` by pinning `cryptography<49` + `--collect-all pdfminer` (`9b6c250`).
  - GitHub Actions run [`51043068291`](https://github.com/Yasora-Labs/YasForma/actions/runs/51043068291) passed `Fast CI verification`, `Desktop Windows-x64` (`Setup.exe`, 5/5 smoke + 12/12 unit), `Desktop macOS-x64` (`x86_64.dmg`, 5/5 smoke + 12/12 unit), `Desktop Linux-amd64` (`.deb`, 5/5 smoke + 12/12 unit), and `Android APK` (`app-debug.apk`, 3/3 unit). (`Desktop macOS-arm64` remained queued on GitHub's shared `macos-15` runner; local `arm64` DMG already verified 5/5 smoke + 12/12 unit.)

## Pending Before Public Release

- Clean-VM install/uninstall verification for Windows `x64` (`Setup.exe` + Explorer context menu) and Linux `amd64` (`.deb`).
- Paid Apple Developer ID signing and notarization for both `arm64` and `x86_64` `.dmg` packages, and paid Authenticode signing for Windows.
- Physical Android device / emulator UI verification and persistent release keystore configuration.
- Trademark/name availability check before any public rename to YasForma.
