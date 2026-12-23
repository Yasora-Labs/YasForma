<p align="center"><img src="assets/icon.svg" width="96" alt="YasForma logo"></p>

# YasForma

**Turn documents into Markdown you can edit.** A local-first converter and Markdown editor for PDF, Word, PowerPoint, Excel, HTML and more, for Windows, macOS, Linux and Android. Alpha: there is no public release yet.

A Yasora Labs product. Desktop conversion is done by Microsoft's [MarkItDown](https://github.com/microsoft/markitdown) 0.1.9. YasForma is an independent project and is not affiliated with or endorsed by Microsoft.

### [Releases](https://github.com/Yasora-Labs/YasForma/releases) (none yet) · [⭐ Star this project](https://github.com/Yasora-Labs/YasForma) · [Issues](https://github.com/Yasora-Labs/YasForma/issues/new)

Your files are converted on your device and are never changed. Pick files or a whole folder, check the result next to the list, fix it in place and save.

| Add and convert | Convert on Android | Tables stay tables |
|---|---|---|
| <img src="docs/screenshots/phone-home.png" width="240" alt="Android start screen listing the supported formats"> | <img src="docs/screenshots/phone-docx.png" width="240" alt="A Word file converted to Markdown on Android"> | <img src="docs/screenshots/phone-xlsx.png" width="240" alt="An Excel sheet converted to a Markdown table on Android"> |

<img src="docs/screenshots/desktop-macos.png" width="740" alt="The macOS window: five converted documents in a queue and the Markdown of the first one in the editor">

<img src="docs/screenshots/desktop-convert.png" width="740" alt="The same window showing a converted spreadsheet">

*The screenshots use made-up demo documents. The first desktop picture is the app window on macOS (run from source), the second the Linux build under a virtual display; the Android pictures come from an emulator.*

## Features

- Batch queue: add files or folders (folders are searched recursively), see the status of every file, remove, clear finished, retry failed, cancel after the current file.
- Markdown preview and editor beside the queue; Copy and Save edits.
- Choose the output folder and what happens to an existing file: skip, rename with a suffix, or overwrite. The choice is remembered.
- Generated names keep the original extension (`report.pdf.md`, `report.docx.md`), so files with the same name never collide.
- Desktop formats: PDF (text), DOCX, PPTX, XLSX/XLS, HTML, XML, TXT, MD, CSV, JSON, EPUB, MSG and ZIP. Images and audio are only partly supported, see [Platform Matrix](docs/PLATFORM_MATRIX.md).
- Android: TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX and XLSX with its own small converter, from the file picker or the Share sheet; save the result or share it. No PDF, no OCR, and complex layouts can lose detail.
- "Check updates" compares your version with the GitHub releases and MarkItDown on PyPI. It never downloads or installs anything.
- Optional: "Summarize" sends the previewed text to an Ollama server on your own computer (127.0.0.1). It asks first and is off until you use it.

## Platform status

| Ready | In development | Open |
|---|---|---|
| macOS Apple silicon (CI installer opened and smoke-tested), Linux amd64 .deb (installed in Docker), Android (debug build) | Windows, macOS Intel: built in CI, not run on a clean machine | iOS |

## Install

There is no public release yet, so there is nothing to download. Planned files, all unsigned, so the system will warn:

| Platform | File | First start | Tested |
|---|---|---|---|
| macOS Apple silicon | `YasForma-macOS-arm64.dmg` | Drag to Applications; Privacy & Security, Open Anyway | Built and run on a Mac; five conversion tests pass in the packaged app |
| macOS Intel | `YasForma-macOS-x86_64.dmg` | Same | CI build and tests only |
| Windows 10/11 x64 | `YasForma-Windows-x64-Setup.exe` | Per-user install; SmartScreen: More info, Run anyway | CI build and tests only; not installed on a clean PC |
| Linux amd64 | `YasForma-Linux-amd64.deb` | `sudo apt install ./YasForma-Linux-amd64.deb` | Installed and smoke-tested in Ubuntu 22.04 (Docker, amd64); no GUI check |
| Android 7.0+ | `YasForma-Android-DEBUG.apk` | Allow installs from this source | Debug build run on an emulator; not on a physical phone |

More in [docs/INSTALL.md](docs/INSTALL.md).

## Privacy

Documents are converted on your device and are not uploaded. The network is used only when you press "Check updates" (GitHub and PyPI) or if you configure a cloud service for a MarkItDown extra. The Android app has no internet permission; its update button opens the releases page in your browser. Converted files can contain private text: review them before you share them. See [SECURITY](docs/SECURITY.md).

## Tools and technologies

- Desktop: Python 3.12, Tkinter, Microsoft MarkItDown 0.1.9, packaged with PyInstaller; Inno Setup (Windows), `.dmg` and `.deb` scripts in `packaging/`.
- Android: Java 17, Android Gradle Plugin 8.9.2, Gradle 8.11.1, minSdk 24, targetSdk 35, no third-party libraries in the app.
- Tests and CI: `unittest` (including a window test under a virtual display), Android unit tests, GitHub Actions on Windows, macOS and Linux.
- Development: human-led, with AI-assisted engineering, automated testing and quality checks. See [docs/TOOLCHAIN.md](docs/TOOLCHAIN.md).

## Build and test

```bash
python -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-desktop.txt
python -m unittest discover -s tests -v
python run_yasforma.py
python scripts/build_desktop.py && python scripts/smoke_desktop.py
```

Android needs JDK 17 and Android SDK 35: `cd android && gradle assembleDebug`.
Release steps and open checks: [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md). More: [Architecture](docs/ARCHITECTURE.md), [Platform Matrix](docs/PLATFORM_MATRIX.md), [Roadmap](docs/ROADMAP.md), [Project Status](docs/PROJECT_STATUS.md), [Known Limitations](docs/KNOWN_LIMITATIONS.md).

## License

[MIT](LICENSE) for the application code. MarkItDown and other bundled components keep their own licences: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The name is not yet cleared for trademark use.
