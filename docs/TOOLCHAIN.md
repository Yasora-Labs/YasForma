# Development Toolchain

Verified engineering tools used for building, testing, and reviewing this repository (kept separate from runtime product features):

- **Languages & Runtimes:** Python 3.12 (desktop build/runtime target), Java 17 (Temurin) + Android SDK 35 / Gradle 8.11.1+ (Android target).
- **Desktop Packaging:** PyInstaller 6.22.3, `iconutil` / `sips` / `hdiutil` (macOS), Inno Setup 6 (Windows CI), `dpkg-deb` (Linux CI).
- **Verification & CI:** `unittest`, `compileall`, `scripts/smoke_desktop.py`, GitHub Actions (`build-release.yml`, `engine-watch.yml`), Gradle `:app:testDebugUnitTest`, `adb`, `gh` (GitHub CLI), `uv`, `rtk`.
- **AI-Assisted Engineering:** Use Paseo for coordination, Claude Code or Antigravity for implementation, and Unslop for UI review where available. Keep human design, review, and testing in the workflow. Verify each target on its own platform.
