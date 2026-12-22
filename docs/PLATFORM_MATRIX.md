# Platform Matrix & Acceptance Gate — YasForma

**Date:** 2026-12-22 · **App version:** `0.4.0-alpha` · **Desktop engine:** Microsoft MarkItDown `0.1.9`

> **Engine boundary:** Desktop builds bundle Microsoft MarkItDown (`0.1.9`) for local-first conversion. The Android companion uses an **independent, lightweight offline Java parser** (`DocumentConverter.java`) and does **not** include Microsoft MarkItDown, PDF extraction, or OCR.

---

## 1. Format Compatibility

### 1.1 Desktop (Windows, macOS, Linux — Microsoft MarkItDown `0.1.9`)

Supported extensions discovered by `src/yasforma/paths.py` (`SUPPORTED`):

| Format | Extensions | Status | Notes |
| --- | --- | --- | --- |
| PDF | `.pdf` | Supported (text-based) | Smoke-tested in frozen macOS `arm64` binary. Scanned/image PDFs require OCR not guaranteed by base MarkItDown. |
| Word | `.docx` | Supported | Smoke-tested in frozen macOS `arm64` binary. |
| PowerPoint | `.pptx` | Supported | Smoke-tested in frozen macOS `arm64` binary. |
| Excel | `.xlsx`, `.xls` | Supported | `.xlsx` smoke-tested in frozen macOS `arm64` binary. |
| Web / Markup | `.html`, `.htm`, `.xml` | Supported | `.html` smoke-tested in frozen macOS `arm64` binary. |
| Structured / Plain Text | `.txt`, `.md`, `.csv`, `.json` | Supported | Processed locally via `convert_local()`. |
| Email / E-book | `.msg`, `.epub` | Supported by MarkItDown | Not in automated smoke suite; test with representative samples before release. |
| Images | `.jpg`, `.jpeg`, `.png` | Partial (EXIF/optional) | Full image description requires an LLM/OCR configuration; not enabled offline by default. |
| Audio | `.wav`, `.mp3` | Partial | `speech_recognition` (`flac-mac`) is excluded from PyInstaller builds due to macOS SDK 10.6.0 incompatibility; audio transcription is unavailable in frozen builds. |
| Archives | `.zip` | Supported | Iterates supported entries inside archive. |

### 1.2 Android Companion (Independent Offline Java Converter)

Implemented in `android/app/src/main/java/org/yasoralabs/yasforma/DocumentConverter.java` (20 MB max source size, 8 MB max uncompressed ZIP entry):

| Format | Extensions | Status | Notes |
| --- | --- | --- | --- |
| Plain Text & Markdown | `.txt`, `.md` | Supported | UTF-8 text passthrough with document heading. |
| HTML | `.html`, `.htm` | Supported | Lightweight regex/entity conversion; unit-tested. |
| CSV | `.csv` | Supported | Markdown table up to 5,000 data rows and 32 columns; unit-tested. |
| JSON & XML | `.json`, `.xml` | Supported | Fenced code blocks (`json` / `xml`). |
| Word | `.docx` | Supported | Extracts `word/document.xml` paragraphs and `heading1`–`heading6` styles. |
| PowerPoint | `.pptx` | Supported | Extracts slide text ordered by slide number. |
| Excel | `.xlsx` | Supported | Extracts `xl/sharedStrings.xml` and worksheet tables (up to 5,000 rows, 32 cols). |
| PDF, XLS, EPUB, MSG, Images, Audio, ZIP | `.pdf`, `.xls`, `.epub`, `.msg`, `.jpg`, `.png`, `.wav`, `.mp3`, `.zip` | **Not Supported** | Explicitly rejected with a clear user message. Android does **not** bundle MarkItDown or OCR. |

---

## 2. iOS / iPadOS & Web Feasibility Analysis

| Platform | Feasibility | Technical & Product Assessment |
| --- | --- | --- |
| **iOS / iPadOS** | **Feasible as a lightweight native companion (not full MarkItDown)** | Bundling Python + `onnxruntime` + `magika` + MarkItDown into an iOS app is impractical due to App Store size, dynamic-library/JIT restrictions, and iOS memory limits. A future iOS/iPadOS release would mirror Android: a native Swift/SwiftUI app using `UIDocumentPickerViewController` + local Office/HTML/CSV/PDFKit text extraction, clearly scoped as a companion rather than the desktop engine. |
| **Web (Browser / WASM)** | **Low feasibility without compromising local-first privacy** | Full MarkItDown relies on native C/C++ dependencies (`onnxruntime`, `lxml`, `pdfplumber` stack) that cannot run cleanly in Pyodide/WASM or exceed practical browser download budgets (>150 MB). A hosted server backend would require uploading user documents, contradicting Yasora's local-first privacy guarantee unless offered strictly as self-hosted Docker. |

---

## 3. Platform Acceptance Matrix

Statuses strictly use: `PASS`, `FAIL`, `BLOCKED`, `NOT TESTED`, `NOT APPLICABLE`.

| Platform | Implementation | Build | Install | Launch | Functional | Responsive UI | Security | Upgrade / Recovery | Physical Device | Release Readiness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **macOS Apple Silicon (`arm64`)** | PASS | PASS (local + CI run `51126332940`) | PASS (local DMG) | PASS | PASS (5/5 smoke + 20/20 unit in CI) | PASS (1040×720, 1200×800) | BLOCKED (Apple Developer ID + notarization) | PASS (settings migration + non-intrusive update check) | PASS (local `arm64` host) | BLOCKED |
| **macOS Intel (`x86_64`)** | PASS | PASS (CI run `51126332940`) | NOT TESTED | PASS (CI frozen binary) | PASS (5/5 smoke + 20/20 unit in CI) | NOT TESTED | BLOCKED (Apple Developer ID + notarization) | NOT TESTED | BLOCKED (no physical Intel Mac) | BLOCKED |
| **Windows 10/11 (`x64`)** | PASS | PASS (CI run `51126332940`) | NOT TESTED | PASS (CI frozen binary) | PASS (5/5 smoke + 20/20 unit in CI) | NOT TESTED | BLOCKED (Authenticode signing) | NOT TESTED | BLOCKED (no physical Windows host) | BLOCKED |
| **Linux (`amd64` `.deb`)** | PASS | PASS (CI run `51126332940`) | NOT TESTED | PASS (CI frozen binary) | PASS (5/5 smoke + 20/20 unit in CI) | NOT TESTED | NOT TESTED | NOT TESTED | BLOCKED (no physical Linux host) | BLOCKED |
| **Android (7.0+ APK)** | PASS | PASS (debug APK, local + CI run `51126332940`) | PASS (phone emulator) | PASS (phone emulator) | PASS (unit tests in CI + DOCX emulator smoke) | PASS (phone portrait) | BLOCKED (persistent release keystore) | NOT TESTED | BLOCKED (emulator only) | BLOCKED |
| **iOS / iPadOS** | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE |
| **Web** | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE | NOT APPLICABLE |

---

## 4. Blocked Release Gates

1. **Clean-OS VM / Installer verification:** Native CI builds and frozen 5/5 conversion smoke tests pass on all four desktop targets — Windows `x64` (`Setup.exe`), macOS Intel (`x86_64` `.dmg`), macOS Apple Silicon (`arm64` `.dmg`), and Linux `amd64` (`.deb`) — plus Android debug APK in CI run [`51126332940`](https://github.com/Yasora-Labs/YasForma/actions/runs/51126332940) (`3fc31b0`); clean-VM install/launch/uninstall and Windows Explorer context-menu checks remain pending.
2. **Code signing & notarization:**
   - Windows: Authenticode certificate.
   - macOS: Apple Developer ID Application certificate + Apple notarization (`notarytool`).
   - Android: Persistent release keystore configured via GitHub Secrets (never committed).
3. **Physical device & UI verification:** Clean-OS desktop UI sizing/DPI checks and physical Android device / emulator SAF open/save/share verification.
4. **Trademark / brand clearance:** YasForma name and trademark availability check (still pending) before any public release tag.
