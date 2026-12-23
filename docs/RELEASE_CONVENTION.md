# Release convention (what the in-app updater expects)

1. Bump `VERSION` (`src/yasforma/__init__.py`), Android `versionName` **and a higher `versionCode`** (`android/app/build.gradle`). Android updates require the same `applicationId` and the same signing key as the installed app, otherwise the installer refuses (user data is never cleared).
2. Build: `python scripts/build_desktop.py && bash packaging/macos/build_dmg.sh`, `cd android && gradle :app:assembleRelease` (signed with the persistent keystore).
3. `python scripts/make_release_assets.py` copies the outputs to `release-assets/` and writes `SHA256SUMS` (`<sha256>  <file>` lines).
4. Tag `vX.Y.Z` (SemVer; `-beta.N` for prereleases) and create a GitHub release on `Yasora-Labs/YasForma` with the assets plus `SHA256SUMS`, and release notes (shown in the update dialog, first 4000 characters). Mark betas as *prerelease*; drafts are ignored. Asset names the app recognises: `*macOS-arm64.dmg`, `*macOS-x86_64.dmg`, `*Windows-x64-Setup.exe`, `*Linux-amd64.deb`, `*.apk`.
5. The updater refuses a download whose SHA256 does not match `SHA256SUMS`, accepts only HTTPS assets of this repo and never runs downloaded code except through the OS installer. A detached signature is not implemented yet.

Updater constants: `REPO` in `src/yasforma/updater.py` and `UpdateLogic.java`. A private repo answers 404 to tokenless checks: publish releases on a public repo (or releases-only mirror) for tokenless updates; otherwise users add a read-only token in Settings (OS keyring / 0600 file on desktop, Android Keystore on Android). No token is bundled.
