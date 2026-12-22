# Installing YasForma (alpha, unsigned)

All builds are unsigned alpha builds: the OS will warn. Do not bypass OS security; follow the documented prompts.

| Platform | Artifact | Install | First-run prompt |
| --- | --- | --- | --- |
| macOS Apple Silicon | `YasForma-macOS-arm64.dmg` | Open the DMG, drag `YasForma.app` to Applications | Gatekeeper blocks unsigned apps: System Settings → Privacy & Security → "Open Anyway" |
| macOS Intel | `YasForma-macOS-x86_64.dmg` | as above | as above |
| Windows 10/11 x64 | `YasForma-Windows-x64-Setup.exe` | Run installer (per-user, no admin) | SmartScreen "More info" → "Run anyway" |
| Linux amd64 | `YasForma-Linux-amd64.deb` | `sudo apt install ./YasForma-Linux-amd64.deb` | none |
| Android 7.0+ | `YasForma-Android-DEBUG.apk` | Allow installs from this source, open the APK | Play Protect may warn (debug-signed) |

Settings live in `~/Library/Application Support/YasForma` (macOS), `%APPDATA%\YasForma` (Windows), `~/.config/yasforma` (Linux).
An install made with the former product name migrates its settings (and default output folder) automatically on first launch; the old files are left in place.
Uninstall: macOS drag the app to Trash; Windows "Apps & features"; Linux `sudo apt remove yasforma`; Android uninstall. User settings and converted output are kept.
