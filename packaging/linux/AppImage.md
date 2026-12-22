# Linux AppImage Packaging Spec

Primary Linux artifact in CI is `Yasora-Studio-Linux-amd64.deb` (`packaging/linux/build_deb.sh`).

To package a portable `x86_64` AppImage from the PyInstaller `dist/YasoraMarkdownStudio` directory on Ubuntu 22.04+:

1. Prepare `AppDir/usr/bin/` from `dist/YasoraMarkdownStudio/`.
2. Copy `packaging/linux/YasoraMarkdownStudio.desktop` to `AppDir/YasoraMarkdownStudio.desktop`.
3. Copy `src/yasora_studio/assets/studio.png` to `AppDir/yasora-markdown-studio.png`.
4. Add an `AppRun` script invoking `exec "$HERE/usr/bin/YasoraMarkdownStudio" "$@"`.
5. Build with a pinned, checksum-verified `appimagetool-x86_64.AppImage`: `ARCH=x86_64 appimagetool AppDir dist/release/Yasora-Studio-Linux-x86_64.AppImage`.
