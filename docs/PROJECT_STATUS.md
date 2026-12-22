# Project Status — 2026-12-22

- **Product:** Yasora Markdown Studio (`0.4.0-alpha`; proposed rebrand: **YasForma**, pending name/trademark availability confirmation).
- **Canonical repository:** `https://github.com/Yasora-Labs/Yasora-Markdown-Studio` (do not rename or force-push).
- **Desktop engine:** Microsoft MarkItDown `0.1.9` (local-first, offline conversion).
- **Android engine:** Independent offline Java converter (TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX, XLSX; no PDF/OCR).

## Current Stage

**Stage 1 (Upgrade & Stabilization):**
- Upgrade plan folded into `docs/` (`ROADMAP.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `SECURITY.md`, `TOOLCHAIN.md`).
- Shared jasmine Glass UI direction and `unslop` pass applied to desktop and Android interfaces, plus desktop Markdown preview/editor pane.
- Android `DocumentConverter.java` XML parser compatibility fixed for Android SDK 35.

## Verification & Release Gates

- **Verified locally (macOS arm64):** Python unit tests, Android Gradle unit tests + debug APK build, and macOS desktop build/smoke tests (see latest QA report).
- **Pending before public release:**
  - Windows x64 Inno Setup build and clean VM install/uninstall verification.
  - macOS Intel (`x86_64`) build, Apple Developer ID signing, and notarization.
  - Linux `amd64` `.deb` build and clean Ubuntu/Debian verification.
  - Physical Android device / emulator UI verification and persistent release keystore configuration.
  - Full transitive third-party license inventory for `markitdown[all]` binary distribution.
  - Trademark/name availability check before any public rename to YasForma.
