# Linux AppImage Packaging Spec

Primary Linux artifact in CI is `YasForma-Linux-amd64.deb` (`packaging/linux/build_deb.sh`).

To package a portable `x86_64` AppImage from the PyInstaller `dist/YasForma` directory on Ubuntu 22.04+:

1. Prepare `AppDir/usr/bin/` from `dist/YasForma/`.
2. Copy `packaging/linux/YasForma.desktop` to `AppDir/YasForma.desktop`.
3. Copy `src/yasforma/assets/yasforma.png` to `AppDir/yasforma.png`.
4. Add an `AppRun` script invoking `exec "$HERE/usr/bin/YasForma" "$@"`.
5. Build with a pinned, checksum-verified `appimagetool-x86_64.AppImage`: `ARCH=x86_64 appimagetool AppDir dist/release/YasForma-Linux-x86_64.AppImage`.
