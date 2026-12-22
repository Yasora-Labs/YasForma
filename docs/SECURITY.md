# Security & Privacy Policy

## Local-First Processing

- **No automatic uploads:** Document conversion runs locally on the user's device. Neither desktop nor Android transmits document contents to Yasora-Labs or third-party servers.
- **No `INTERNET` permission on Android:** `AndroidManifest.xml` declares no network permissions. All Android conversions use Storage Access Framework (SAF) URIs in memory with a 20 MB bounded read limit (`MAX_SOURCE_BYTES`).
- **Source immutability:** Input files are never modified. Desktop writes outputs atomically to a separate destination directory (default: `~/Documents/Yasora Markdown Studio`) using temporary files and `os.replace()`.

## Input & Filesystem Safety

- **Symlink & loop protection:** Desktop folder traversal (`os.walk(..., followlinks=False)`) skips symbolic links and excludes the output directory from input scanning to prevent infinite `.md.md` conversion loops.
- **URL restriction:** Desktop calls `MarkItDown.convert_local()` rather than URL-accepting APIs.
- **XXE hardening (Android):** `DocumentConverter.parseXml()` disables DOCTYPE declarations, external general/parameter entities, external DTD loading, XInclude, and entity reference expansion.
- **Zip entry limits (Android):** `DocumentConverter.readEntry()` enforces bounded decompression to mitigate zip-bomb / memory-exhaustion payloads.

## Updates & Supply Chain

- **Read-only update checks:** Desktop `Check Updates` queries public PyPI and GitHub Releases JSON APIs with a 7-second timeout. No user data or file paths are sent.
- **No runtime code execution:** Frozen desktop binaries never run `pip install` or download executable code. Updates ship as full, versioned, checksummed releases.
- **Least privilege:** Windows Inno Setup installs per-user (`PrivilegesRequired=lowest`) and removes only registry keys it owns on uninstall.

## Reporting Vulnerabilities

Report security issues privately to the Yasora-Labs maintainers via the canonical repository before public disclosure. Do not commit secrets, keystores, `.env` files, or private user documents to Git.
