# Optional Local Engines — Feasibility & Size Evaluation

Evaluated on macOS `arm64` host (`2026-12-22`) to guide Stage 2–3 expansion without bloating the base installer (`Yasora-Studio-macOS-arm64.dmg` ~169 MB) or requiring paid APIs.

| Engine / Tool | Host Version | Installed Size (Cellar / Footprint) | License | Feasibility & Recommendation |
| --- | --- | --- | --- | --- |
| **Tesseract OCR** (`tesseract`) | `5.5.5` | `26 MB` (+ traineddata per language, ~4–15 MB each) | Apache-2.0 | **High feasibility (opt-in):** Lightweight, fully offline, supports English/German/Persian (`eng`, `deu`, `fas`). Best integrated via `ocrmypdf` or system-detected `tesseract` binary rather than bundling all language packs in base installer. |
| **OCRmyPDF** (`ocrmypdf`) | `17.15.1` | `52 MB` (+ Tesseract + Ghostscript/qpdf) | MPL-2.0 | **High feasibility (opt-in):** Ideal for scanned PDFs before passing to MarkItDown. Recommend optional downloadable pack or host-PATH detection with explicit size/license prompt. |
| **Pandoc** (`pandoc`) | `3.14` | `279 MB` | GPL-2.0-or-later | **Medium feasibility (external tool / opt-in):** Adds 279 MB and GPL-2.0-or-later licensing if bundled directly. Recommend invoking user-installed `pandoc` via subprocess (preserving MIT app license) for DOCX/HTML/LaTeX/EPUB export. |
| **Docling** | Not installed on host | ~1.5–2.5 GB (PyTorch + HuggingFace vision/layout models) | MIT | **Low base-bundle feasibility (separate download):** Too large for base installer. Suitable only as an explicit, user-confirmed optional download with SHA256 verification and disk-space check for scientific PDFs/tables/formulas. |
| **Ollama** (`ollama`) | `0.40.23` | Runtime + local LLM weights (~2–8 GB per model) | MIT | **Stage 3 opt-in connector:** Local HTTP API (`localhost:11434`) for optional summarization/translation/Q&A. Zero base-installer bloat; must remain strictly opt-in so local-first conversion stays default. |

## Policy Summary

1. **No forced base-installer bloat:** Keep the core desktop bundle focused on `markitdown[all]` (~169 MB DMG).
2. **No paid APIs required:** All evaluated engines run 100% locally.
3. **Consent & verification:** Any future downloadable engine pack must display download size, license, and SHA256 checksum verification before installation.
