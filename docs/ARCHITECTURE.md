# Architecture — Clean Core, Capability-Based Engines

## Current Implemented Components (0.4.0-alpha)

```text
Yasora Markdown Studio (source repo)
  src/yasora_studio/
    app.py        desktop UI (jasmine Glass theme) + batch queue + Markdown preview/editor + worker/cancellation
    paths.py      recursive discovery + symlink/output-loop exclusion + collision avoidance
    converter.py  single-file atomic conversion via Microsoft MarkItDown convert_local()
    updates.py    read-only PyPI / GitHub Releases version checks
    assets/       flat jasmine-mark app icons (PNG/ICO/ICNS)
  scripts/
    build_desktop.py    PyInstaller frozen runtime and MarkItDown dependencies
    smoke_desktop.py    real conversion smoke tests in frozen EXE/app/binary
    check_engine.py     upstream MarkItDown version monitoring
  packaging/
    windows/            Inno Setup; per-user context-menu registration
    macos/              DMG; Apple Silicon and Intel built independently
    linux/              DEB + .desktop integration
  android/
    Android Java UI (SAF picker/save/share) and separate limited offline converter
  .github/workflows/
    build-release.yml   native build/test/release staging
    engine-watch.yml    opens issue when upstream stable version changes
```

## Engine Boundaries

- **Desktop engine:** Imported only through `converter.convert_one()`; the UI is decoupled from MarkItDown internals. Calls `convert_local()` rather than URL-accepting APIs because the app only processes local filesystem documents.
- **Android engine:** Uses an independent, offline Java parser (`DocumentConverter.java`) for TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX, and XLSX. No PDF, OCR, or Python/ONNX runtime is bundled on Android. Platform capability differences are explicitly disclosed in the UI and documentation.

## Update Contract

1. On demand, the UI reads public PyPI metadata and GitHub Releases metadata (read-only; no file content transmitted).
2. When a new MarkItDown stable release is published, `.github/workflows/engine-watch.yml` opens a review issue.
3. Maintainers update the pinned dependency, run tests across target OSes, audit transitive licenses, build signed packages, and stage a release.
4. Users install the new complete package. Frozen binaries never run `pip install --upgrade` or download arbitrary executable modules at runtime.

## Target Architecture (Planned Stages 2–3)

- **Conversion tiers:** Keep MarkItDown as the fast local baseline; evaluate optional Docling and local OCR engines for complex scientific PDFs, tables, and formulas, subject to license, memory, and accuracy benchmarks.
- **Workspace:** Drag-and-drop batch queue, split source/Markdown preview and editor, metadata, and local search.
- **Optional local AI:** Opt-in local Ollama connector for summarization, translation, and document chat; no paid API or cloud upload required by default.
- **Optional downloadable engines:** Explicit size disclosure, user confirmation, checksum/signature verification, progress, and rollback. No executable downloads via app-store update channels where policy prohibits.
- **Isolation & safety:** Conversion runs in background workers with cancellation, bounded reads, sanitized Markdown/HTML handling, and zero modification of source input files.
