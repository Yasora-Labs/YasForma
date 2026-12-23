# Building the desktop apps (macOS, Windows, Linux)

The desktop app is the existing Tk/Python app frozen with PyInstaller (`scripts/build_desktop.py`). PyInstaller does not
cross-compile, so each OS is built on its own runner by the `desktop` matrix in `.github/workflows/build-release.yml`.
Nothing here publishes a release: the workflow only uploads artifacts on `workflow_dispatch`, and stages a **draft**
prerelease on a `v*` tag.

## Artifacts and names (the in-app updater matches on the name suffix)

| OS | Artifact | Built by | Updater picks it when |
|---|---|---|---|
| macOS arm64 / x64 | `YasForma-macOS-arm64.dmg`, `YasForma-macOS-x86_64.dmg` (contains `YasForma.app`) | `packaging/macos/build_dmg.sh` | `platform.machine()` matches |
| Windows x64 | `YasForma-Windows-x64-Setup.exe` (Inno Setup, per-user, no admin) | `packaging/windows/YasForma.iss` | installed copy (`unins000.exe` beside the exe) or source run |
| Windows x64 | `YasForma-Windows-x64-portable.zip` (unzip and run) | `Compress-Archive` step | frozen copy without `unins000.exe` |
| Linux amd64 | `YasForma-Linux-amd64.deb` | `packaging/linux/build_deb.sh` | default on Linux |
| Linux x86_64 | `YasForma-Linux-x86_64.AppImage` | `packaging/linux/build_appimage.sh` | `$APPIMAGE` is set (running as an AppImage) |
| all | `SHA256SUMS.txt` (job `sums`) | `sha256sum *` over every artifact | always; the updater refuses an asset whose hash is missing or wrong |

For the portable zip and the AppImage the updater verifies the download and then only shows the file in the file
manager; the user swaps it in. Setup/DMG/DEB open the platform's own installer.

Run a build without a release: GitHub > Actions > "Build all platform installers" > Run workflow (pick the branch).
Locally, on the target OS: `pip install -r requirements-desktop.txt && python scripts/build_desktop.py`, then the
matching `packaging/...` script.

## 'Open with' / right-click integration

One table drives all three platforms: `src/yasforma/openwith.FILE_TYPES` (a test asserts it equals the converter's
`paths.SUPPORTED`: pdf docx pptx xlsx xls html htm csv json xml txt md msg epub jpg jpeg png wav mp3 zip).
`python scripts/gen_openwith.py` regenerates `packaging/linux/YasForma.desktop` and `packaging/windows/openwith.iss`;
tests fail if the committed copies drift.

- **macOS**: `build_desktop.py` writes `CFBundleDocumentTypes` (Viewer role, `LSHandlerRank=Alternate`, extensions + UTIs)
  into `Info.plist`, so YasForma shows under Finder > Open With without taking over any default app. Files arrive as the
  `::tk::mac::OpenDocument` Apple event. A Finder Quick Action is not included.
- **Windows**: the installer task "Show YasForma in the Open with list" adds a per-user ProgID (`YasForma.Document`) and one
  `OpenWithProgids` value per extension (HKCU, uninstalled cleanly, no default changed). The older "Convert to Markdown
  (YasForma)" right-click verb is kept. No 'Send to' entry. The portable zip registers nothing.
- **Linux**: `YasForma.desktop` has `Exec=... %F` and `MimeType=` for the same list. All of those types exist in
  shared-mime-info, so no extra mime-info XML is shipped. The deb installs it to `/usr/share/applications` (the desktop
  database is refreshed by dpkg triggers). The AppImage carries the same file but does not install it into the menu
  unless the user uses an integration tool such as AppImageLauncher.

Handling the path (`openwith.accept_path`, used for argv, Apple events and forwarded launches): must be a regular
file or a folder, not a symlink, not a URL, no NUL, supported extension, at most 512 MB; `..` is normalised away. The
file is only queued for the normal converter (which already caps ZIP bombs); it is never executed or imported.
If the app is already running, a second launch writes the path into `<settings dir>/inbox/` and exits; the running
window polls it every 0.5 s (a heartbeat file marks a live instance) and re-validates every path.

## Rating

`Rate` (title bar) opens a 1-5 star dialog; a gentle once-per-version prompt appears after a batch converts at least one
file, with "Not now" and "Don't ask again". The rating is stored only in the local `settings.json`
(`rating`, `rating_prompted`, `rating_never`). Nothing is sent. GitHub has no star ratings, so after rating the dialog offers
**Star us on GitHub** (opens the repo page) and **Write a review** (opens a prefilled new-issue page, since Discussions
are disabled on this repo; flip `rating.DISCUSSIONS_ENABLED` if that changes). The user submits it themselves; no
credentials or API calls are involved.

## Signing and what users will see (all builds are unsigned)

- **macOS**: the app is ad-hoc signed only, not notarized. Gatekeeper blocks first launch ("cannot be verified"); users
  must right-click > Open, or allow it in System Settings > Privacy & Security. Real distribution needs an Apple Developer
  ID (99 USD/yr), `codesign --options runtime` and `notarytool`.
- **Windows**: unsigned installer and exe trigger SmartScreen ("Windows protected your PC" > More info > Run anyway),
  and the reputation warning persists until a code-signing certificate (OV/EV, or Azure Trusted Signing) is used.
  Antivirus false positives on PyInstaller binaries are common.
- **Linux**: no signing gate. AppImage needs `chmod +x` and, on newer distros, `libfuse2` (or run with
  `--appimage-extract-and-run`). The deb is not in an apt repository, so there are no automatic updates except this app's own.
- Integrity today is the SHA256SUMS check in the updater, which proves the download matches the release, not who built it.

## Not covered

ARM Windows and ARM Linux builds; RPM/Flatpak/Snap; a Finder Quick Action; Windows 11 modern-menu (top-level) entries
(the legacy verb appears under "Show more options"); Android 'Open with' and rating (this document is desktop only).
