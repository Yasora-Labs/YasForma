# Security & Privacy Policy

## Local-First Processing

- **No automatic uploads:** Document conversion runs locally on the user's device. Neither desktop nor Android transmits document contents to Yasora-Labs or third-party servers.
- **Network on Android is updater-only:** `AndroidManifest.xml` declares `INTERNET` and `REQUEST_INSTALL_PACKAGES` solely for the in-app updater (GitHub Releases, HTTPS, generic User-Agent, SHA256SUMS verified, same-app higher-versionCode check). Document conversion never touches the network. All Android conversions use Storage Access Framework (SAF) URIs in memory with a 20 MB bounded read limit (`MAX_SOURCE_BYTES`).
- **Source immutability:** Input files are never modified. Desktop writes outputs atomically to a separate destination directory (default: `~/Documents/YasForma`) using temporary files and `os.replace()`.

## Input & Filesystem Safety

- **Symlink & loop protection:** Desktop folder traversal (`os.walk(..., followlinks=False)`) skips symbolic links and excludes the output directory from input scanning to prevent infinite `.md.md` conversion loops.
- **URL restriction:** Desktop calls `MarkItDown.convert_local()` rather than URL-accepting APIs.
- **XXE hardening (Android):** `DocumentConverter.parseXml()` disables DOCTYPE declarations, external general/parameter entities, external DTD loading, XInclude, and entity reference expansion.
- **Zip entry limits (Android):** `DocumentConverter.readEntry()` enforces bounded decompression to mitigate zip-bomb / memory-exhaustion payloads.

## Updates & Supply Chain

- **In-app update (see `docs/RELEASE_CONVENTION.md`):** at most one check per 24h (toggle in Updates), manual check, beta toggle, silent when offline, no telemetry. Optional read-only token: desktop keyring or 0600 file (documented shortcut), Android Keystore AES-GCM; never sent to non-GitHub hosts. Downloads are refused on SHA256 mismatch or outside the configured repo; desktop backs up the settings folder before handing the DMG to macOS and offers a restore if the new version never confirmed a clean start.

- **Read-only update checks:** Desktop `Check Updates` queries public PyPI and GitHub Releases JSON APIs with a 7-second timeout. No user data or file paths are sent.
- **No runtime code execution:** Frozen desktop binaries never run `pip install` or download executable code. Updates ship as full, versioned, checksummed releases.
- **Least privilege:** Windows Inno Setup installs per-user (`PrivilegesRequired=lowest`) and removes only registry keys it owns on uninstall.

## Reporting Vulnerabilities

Report security issues privately to the Yasora-Labs maintainers via the canonical repository before public disclosure. Do not commit secrets, keystores, `.env` files, or private user documents to Git.
