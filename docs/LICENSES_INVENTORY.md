# Transitive License Inventory (`markitdown[all]==0.1.9`)

Generated from the Python 3.12 desktop build environment (`requirements-desktop.txt`). For public binary distribution, bundle upstream license texts alongside the application.

| Package | Version | License |
| --- | --- | --- |
| `altgraph` | `0.17.5` | MIT |
| `azure-ai-contentunderstanding` | `1.2.0b3` | MIT |
| `azure-ai-documentintelligence` | `1.0.2` | MIT |
| `azure-core` | `1.41.0` | MIT |
| `azure-identity` | `1.27.1` | MIT |
| `beautifulsoup4` | `4.15.0` | MIT |
| `certifi` | `2026.11.20` | MPL-2.0 |
| `cffi` | `2.1.1` | MIT-0 |
| `charset-normalizer` | `3.5.3` | MIT |
| `click` | `8.5.1` | BSD-3-Clause |
| `cobble` | `0.1.4` | BSD |
| `cryptography` | `51.0.1` | Apache-2.0 OR BSD-3-Clause |
| `defusedxml` | `0.7.1` | PSFL |
| `et_xmlfile` | `2.0.0` | MIT |
| `flatbuffers` | `26.12.11` | Apache-2.0 |
| `idna` | `3.22` | BSD-3-Clause |
| `isodate` | `0.7.2` | BSD-3-Clause |
| `lxml` | `6.2.1` | BSD-3-Clause |
| `macholib` | `1.16.4` | MIT |
| `magika` | `1.0.3` | Apache-2.0 |
| `mammoth` | `1.13.1` | BSD-2-Clause |
| `markdownify` | `1.2.4` | MIT |
| `markitdown` | `0.1.9` | MIT |
| `msal` | `1.40.0` | MIT |
| `msal-extensions` | `1.3.1` | MIT |
| `numpy` | `2.5.5` | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| `olefile` | `0.47` | BSD |
| `onnxruntime` | `1.32.0` | MIT |
| `openpyxl` | `3.1.5` | MIT |
| `packaging` | `26.4` | Apache-2.0 OR BSD-2-Clause |
| `pandas` | `3.1.2` | BSD-3-Clause |
| `pdfminer.six` | `20260107` | MIT |
| `pdfplumber` | `0.11.11` | MIT |
| `pillow` | `13.0.0` | MIT-CMU |
| `protobuf` | `7.37.1` | BSD-3-Clause |
| `pycparser` | `3.12` | BSD-3-Clause |
| `pydub` | `0.25.1` | MIT |
| `pyinstaller` | `6.22.3` | GPLv2-or-later with bootloader exception (build-time packager) |
| `pyinstaller-hooks-contrib` | `2026.11` | Apache-2.0 / GPLv2 (build-time hooks) |
| `PyJWT` | `2.15.1` | MIT |
| `pypdfium2` | `5.16.0` | BSD-3-Clause / Apache-2.0 |
| `python-dateutil` | `4.0.0` | BSD-3-Clause |
| `python-docx` | `1.2.0` | MIT |
| `python-pptx` | `1.0.2` | MIT |
| `reportlab` | `4.4.2` | BSD (build-time test fixture generator) |
| `requests` | `2.34.2` | Apache-2.0 |
| `setuptools` | `84.2.1` | MIT |
| `soupsieve` | `4.1.6` | MIT |
| `SpeechRecognition` | `3.18.0` | BSD-3-Clause (excluded from frozen desktop build; online Google Speech API unused) |
| `typing_extensions` | `4.16.0` | PSF-2.0 |
| `tzdata` | `2026.6` | Apache-2.0 |
| `urllib3` | `2.8.1` | MIT |
| `xlrd` | `2.0.2` | BSD |
| `xlsxwriter` | `3.3.7` | BSD-2-Clause |
| `youtube-transcript-api` | `1.2.6` | MIT |

## Notes

- **PyInstaller:** Distributed under GPLv2-or-later with a special exception permitting distribution of non-GPL/MIT frozen applications using the PyInstaller bootloader.
- **SpeechRecognition:** Excluded from the frozen desktop bundle (`--exclude-module speech_recognition`) because its `flac-mac` binary targets macOS SDK 10.6.0 (incompatible with Apple hardened runtime/notarization) and MarkItDown only invokes it for online speech recognition.
- **MPL-2.0 (`certifi`):** File-level copyleft; unmodified `certifi` bundle satisfies MPL-2.0 source availability via upstream PyPI/GitHub reference and notice retention.
