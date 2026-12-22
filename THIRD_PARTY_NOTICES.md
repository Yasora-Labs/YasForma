# Third-party attribution

This independent MIT-licensed wrapper uses **Microsoft MarkItDown**, maintained at https://github.com/microsoft/markitdown and distributed under the MIT License. Copyright and trademarks of Microsoft and other upstream authors remain theirs; Yasora Markdown Studio is not sponsored or endorsed by Microsoft.

The desktop release bundles Python and `markitdown[all]` dependencies (including Magika, ONNX Runtime, NumPy, pandas, Azure SDK, Pillow, pdfplumber, pypdfium2, lxml, and others). A full transitive package and license inventory is recorded in [docs/LICENSES_INVENTORY.md](docs/LICENSES_INVENTORY.md). For public binary distribution, the maintainer MUST bundle required upstream license texts and copyright notices alongside the installer.

`SpeechRecognition` (and its legacy `flac-mac` binary) is excluded from frozen desktop binaries because it is unused by local document conversion and incompatible with macOS hardened runtime signing.

The Android version uses a separate Java converter without Microsoft's engine. Java/Android platform licenses still apply.
