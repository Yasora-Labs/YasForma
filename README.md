<p align="center"><img src="assets/icon.svg" width="96" alt="YasForma logo"></p>

# YasForma — Intelligent Document & Productivity Studio

**Transform documents into usable knowledge.** Local-first, cross-platform document conversion and Markdown editing — powered by Microsoft's [MarkItDown](https://github.com/microsoft/markitdown) on Windows, macOS and Linux.

**Product:** Yasora Labs · **App version:** 0.4.0-alpha (formerly *Yasora Markdown Studio*; trademark review pending) · **Bundled desktop engine target:** MarkItDown 0.1.9 · **License:** MIT (application code). Independent project; not affiliated with or endorsed by Microsoft.

> **Release status (22 Dec 2026):** Stage 1 source and local macOS arm64 / Android debug builds verified. Windows, macOS Intel, Linux `.deb` native builds, code signing, Apple notarization, and physical device QA remain pending before any public stable release. Do not publish a public stable release before the checklist passes.

## What users get after a verified GitHub build

| Target | Artifact | End-user requirements |
| --- | --- | --- |
| Windows 10/11 x64 | `YasForma-Windows-x64-Setup.exe` | Double-click install; no Python or uv. Start Menu. Optional Explorer right-click actions. |
| macOS Apple Silicon | `YasForma-macOS-arm64.dmg` | Drag `.app` into Applications; no separate Python. Unsigned until signing configured. |
| macOS Intel | `YasForma-macOS-x86_64.dmg` | Drag `.app` into Applications; no separate Python. Unsigned until signing configured. |
| Ubuntu/Debian x64 | `YasForma-Linux-amd64.deb` | Install DEB; bundled Python. Host GUI/OS libraries still apply. |
| Android 7.0+ | `YasForma-Android-signed.apk` when signing is configured, otherwise `YasForma-Android-DEBUG.apk` | Android app with **limited, separate offline converter**, not Microsoft MarkItDown. |

### Desktop features

- Jasmine Glass UI with batch queue and live Markdown preview/editor: choose files or folders, convert folders recursively, inspect and edit converted Markdown, view progress and logs, choose output destination, cancel after the current file, and choose collision handling (`Skip existing`, `Rename with suffix`, or `Overwrite`), with per-user settings persistence.
- First-run default output: `~/Documents/YasForma` (Windows: `%USERPROFILE%\Documents\YasForma`; path can be changed).
- Fully local conversions by default. The bundled MarkItDown library performs the conversion; the app does not upload user documents. Cloud-supported MarkItDown extras may require explicitly configured third-party cloud services.
- Retains original extensions in generated names (`report.pdf.md`, `report.docx.md`) to avoid output collisions. Input documents are never modified.
- **Check Updates** button checks stable MarkItDown on PyPI and the YasForma GitHub Releases API. It does not silently download or execute code. Upgrade by installing a newly built, tested release containing the newer engine.
- Windows installer registers Start Menu launcher and optional per-user Explorer file/folder context actions. The Desktop shortcut is opt-in to avoid problems with redirected/protected Desktop folders.

### Android feature distinction

The Android source, under `android/`, uses an independent Java document parser and Android's document picker. It currently handles TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX and XLSX. **No PDF, OCR or Microsoft's full Python engine on Android.** The APK can be built without your own server or cloud credentials. Large or complex files may lose fidelity. The Android update button opens the GitHub releases page; it does not silently update the APK.

## Getting the actual installers

1. Create or use the **public** repository `YasForma` under the `Yasora-Labs` organization, or run the included guarded PowerShell publisher from your Windows machine after a source review.
2. Push all source files including `.github/workflows/build-release.yml`.
3. In **Actions**, run `Build all platform installers (draft release only)` using `workflow_dispatch`. This compiles on **each target operating system** (required by PyInstaller), runs tests and uploads artifacts to that workflow run.
4. After debugging any failing platform job, create/push a `v0.4.0-alpha.1` tag. The workflow will rebuild everything and create a **DRAFT** GitHub pre-release with the artifacts and `SHA256SUMS.txt`. Publishing is deliberately a manual maintainer decision.
5. Validate the installers on clean Windows/macOS/Linux virtual machines and an Android device. Configure code-signing, macOS notarization and a persistent Android keystore before final public release.

**Caution:** GitHub Actions workflows are build recipes, not evidence that working installers already exist. The action may fail until platform-specific dependencies and native testing are completed.

## Developer quick start

```bash
python -m venv .venv
# activate it according to your platform
python -m pip install -r requirements-desktop.txt
python -m unittest discover -s tests -v
python run_yasforma.py
python scripts/build_desktop.py
python scripts/smoke_desktop.py
```

For Android, use Android Studio or the Gradle/GitHub workflow from `android/`. The Android source requires Android SDK 35, Gradle 8.11.1 and JDK 17.

## Installation and update safety

- Windows installer uses **Inno Setup** with per-user, lowest privilege installation. Registry keys it owns are removed during uninstall; no Defender or PowerShell execution-policy changes.
- Do not install into `D:\Software` or bypass Controlled Folder Access in order to build or run this product. Installation is under the current user's app directory.
- Desktop frozen binaries must **not** `pip install --upgrade` into PyInstaller's runtime. The `Check Updates` button is informational; rebuilding each OS release is the safe supported engine-update path.
- Output can contain private text from source documents; review before uploading to chatbots or GitHub. User documents are not committed to this project.
- macOS and Windows unsigned releases can trigger OS security warnings. Do not bypass those warnings for third-party distribution; publish properly signed packages.

See [Desktop builds, Open with, rating](docs/BUILD_DESKTOP.md), [Architecture](docs/ARCHITECTURE.md), [Platform Matrix](docs/PLATFORM_MATRIX.md), [Roadmap](docs/ROADMAP.md), [Project Status](docs/PROJECT_STATUS.md), [Security](docs/SECURITY.md), [Toolchain](docs/TOOLCHAIN.md), [Release Checklist](docs/RELEASE_CHECKLIST.md), [Known Limitations](docs/KNOWN_LIMITATIONS.md), and [Claude review handoff](handoff.md).

## Engineering note

Development uses AI-assisted engineering tools alongside human design, review, and testing. Verified development tools are documented in [docs/TOOLCHAIN.md](docs/TOOLCHAIN.md).
