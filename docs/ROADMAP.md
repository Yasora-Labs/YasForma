# Roadmap — Yasora Markdown Studio (proposed: YasForma)

Proposed rebrand: **Yasora Markdown Studio → YasForma** (pending trademark and name availability verification; canonical repository remains `Yasora-Labs/Yasora-Markdown-Studio` until confirmed).

## Stage 1 — Foundation, UI Craft, Preview & Build Verification (Current)

- [x] Preserve canonical Git history, product identifiers, upstream MIT attribution, and local-first defaults.
- [x] Fold upgrade planning documents into `docs/` (`ROADMAP.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `SECURITY.md`, `TOOLCHAIN.md`).
- [ ] Apply shared Yasora Labs **jasmine branding** and **Glass UI** design tokens (refined via `unslop` audit) to desktop and Android UIs.
- [ ] Deliver Stage 1 desktop Markdown preview/editor pane alongside batch conversion, cancellation, and conversion logs.
- [ ] Fix Android SDK 35 compilation (`DocumentConverter.java` `XMLConstants` compatibility) and verify Gradle unit tests + debug APK build.
- [ ] Build and smoke-test macOS `.app` / `.dmg` locally with Python 3.12 + PyInstaller.

## Stage 2 — Enhanced Document Workflows

- [ ] Drag-and-drop input support and richer batch queue management on desktop.
- [ ] Evaluate optional local OCR, Docling, and Pandoc export engines with representative German, English, Persian, and scientific PDFs (accuracy, memory, license, and installer size audit).
- [ ] Optional downloadable engine packs with explicit size disclosure, user consent, checksum/signature verification, and rollback.

## Stage 3 — Optional Local AI & Cross-Platform Expansion

- [ ] Optional local Ollama connector for summarization, translation, and document Q&A (strictly opt-in; local-first conversion remains default).
- [ ] Evaluate iOS PWA / companion architecture and Linux AppImage/Flatpak packaging.
- [ ] Complete organization-wide release QA, code signing (Authenticode, Apple Developer ID + notarization, persistent Android keystore), and store/privacy compliance gates before any public stable release.
