# Roadmap — Yasora Markdown Studio (proposed: YasForma)

Proposed rebrand: **Yasora Markdown Studio → YasForma** (pending trademark and name availability verification; canonical repository remains `Yasora-Labs/Yasora-Markdown-Studio` until confirmed).

## Stage 1 — Foundation, UI Craft, Preview & Build Verification (Completed)

- [x] Preserve canonical Git history, product identifiers, upstream MIT attribution, and local-first defaults.
- [x] Fold upgrade planning documents into `docs/` (`ROADMAP.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `SECURITY.md`, `TOOLCHAIN.md`).
- [x] Apply shared Yasora Labs **jasmine branding** and **Glass UI** design tokens (refined via `unslop` audit) to desktop and Android UIs.
- [x] Deliver Stage 1 desktop Markdown preview/editor pane alongside batch conversion, cancellation, and conversion logs.
- [x] Fix Android SDK 35 compilation (`DocumentConverter.java` `XMLConstants` compatibility) and verify Gradle unit tests + debug APK build.
- [x] Build and smoke-test macOS `.app` / `.dmg` locally with Python 3.12 + PyInstaller.

## Stage 2 — Enhanced Document Workflows (In Progress)

- [x] Richer desktop batch queue management (per-file status, remove selected, clear completed, retry failed, open output folder) and graceful drag-and-drop / macOS OpenDocument support.
- [x] Record full transitive license inventory for `markitdown[all]` (`docs/LICENSES_INVENTORY.md` + `THIRD_PARTY_NOTICES.md`).
- [x] Resolve PyInstaller `speech_recognition/flac-mac` macOS SDK 10.6.0 signing/notarization blocker.
- [x] Evaluate optional local OCR (`tesseract`, `ocrmypdf`), Docling, and Pandoc feasibility (`docs/OPTIONAL_ENGINES.md`).
- [ ] Optional downloadable engine packs with explicit size disclosure, user consent, checksum/signature verification, and rollback.

## Stage 3 — Optional Local AI & Cross-Platform Expansion

- [ ] Optional local Ollama connector for summarization, translation, and document Q&A (strictly opt-in; local-first conversion remains default).
- [ ] Evaluate iOS PWA / companion architecture and Linux AppImage/Flatpak packaging.
- [ ] Complete organization-wide release QA, code signing (Authenticode, Apple Developer ID + notarization, persistent Android keystore), and store/privacy compliance gates before any public stable release.
