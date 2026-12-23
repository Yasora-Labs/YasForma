#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -x dist/YasForma/YasForma ] || { echo "Missing PyInstaller Linux binary"; exit 1; }
package=build/deb/yasforma
mkdir -p "$package/DEBIAN" "$package/opt/yasforma" "$package/usr/share/applications" "$package/usr/share/icons/hicolor/256x256/apps" dist/release
cp -a dist/YasForma/. "$package/opt/yasforma/"
cat > "$package/DEBIAN/control" <<'CONTROL'
Package: yasforma
Version: 0.4.1
Section: utils
Priority: optional
Architecture: amd64
Maintainer: Yasora-Labs <opensource@users.noreply.github.com>
Depends: libc6, libx11-6
Description: Local graphical Markdown document conversion powered by MarkItDown
 Includes an app-private Python runtime and dependencies.
CONTROL
cat > "$package/usr/share/applications/yasforma.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=YasForma
Comment=Convert documents to Markdown locally
Exec=/opt/yasforma/YasForma %f
TryExec=/opt/yasforma/YasForma
Icon=yasforma
Categories=Office;Utility;
Terminal=false
MimeType=text/plain;text/html;application/pdf;
DESKTOP
cp src/yasforma/assets/yasforma.png "$package/usr/share/icons/hicolor/256x256/apps/yasforma.png"
dpkg-deb --root-owner-group --build "$package" "dist/release/YasForma-Linux-amd64.deb"
