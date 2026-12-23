#!/bin/bash
# Portable x86_64 AppImage from the PyInstaller dist/YasForma directory. Needs network once (pinned, checksum-verified appimagetool).
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -x dist/YasForma/YasForma ] || { echo "Missing PyInstaller Linux binary"; exit 1; }
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/1.9.0/appimagetool-x86_64.AppImage"
TOOL_SHA256="46fdd785094c7f6e545b61afcfb0f3d98d8eab243f644b4b17698c01d06083d1"
rm -rf build/appimage && mkdir -p build/appimage/AppDir/usr/bin dist/release
cp -a dist/YasForma/. build/appimage/AppDir/usr/bin/
cp packaging/linux/YasForma.desktop build/appimage/AppDir/YasForma.desktop
cp src/yasforma/assets/yasforma.png build/appimage/AppDir/yasforma.png
printf '#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")"\nexec "$HERE/usr/bin/YasForma" "$@"\n' > build/appimage/AppDir/AppRun
chmod +x build/appimage/AppDir/AppRun
curl -fsSL -o build/appimage/appimagetool "$TOOL_URL"
echo "$TOOL_SHA256  build/appimage/appimagetool" | sha256sum -c -
chmod +x build/appimage/appimagetool
# APPIMAGE_EXTRACT_AND_RUN: CI runners have no FUSE.
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 build/appimage/appimagetool build/appimage/AppDir dist/release/YasForma-Linux-x86_64.AppImage
