#!/bin/bash
# Package the checked dist tree without modifying the tarball layout.
set -euo pipefail
umask 022
build=${BUILD_DIR:-/build}
. /etc/os-release
arch=$(dpkg --print-architecture)
version="$(cat VERSION)~dev1-1.${VERSION_CODENAME}"
case "$ID" in
  debian) jpeg=libjpeg62-turbo ;;
  ubuntu) jpeg=libjpeg-turbo8 ;;
  *) exit 2 ;;
esac
pkg=$(mktemp -d)
chmod 755 "$pkg"
trap 'rm -rf "$pkg"' EXIT
mkdir "$pkg/DEBIAN"
cp -a "$build/dist/usr/local" "$pkg/usr"
install -Dm644 LICENSE "$pkg/usr/share/doc/wkhtmltox/copyright"
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: wkhtmltox
Version: 1:$version
Architecture: $arch
Section: utils
Priority: optional
Maintainer: dalexhu <216039690+dalexhu@users.noreply.github.com>
Homepage: https://github.com/dalexhu/wkhtmltopdf
Depends: ca-certificates, fontconfig, fonts-dejavu-core, libc6, libfontconfig1, libfreetype6, libgcc-s1, $jpeg, libpng16-16t64, libssl3t64, libstdc++6, libx11-6, libxrender1, zlib1g
Conflicts: wkhtmltopdf, libwkhtmltox0, libwkhtmltox-dev
Description: HTML to PDF and image tools with patched Qt (development build)
 Includes libwkhtmltox and its C headers. Use only with trusted inputs.
CONTROL
echo 'activate-noawait ldconfig' > "$pkg/DEBIAN/triggers"
(cd "$pkg" && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
cd "$build"
deb="wkhtmltox_${version}_${arch}.deb"
dpkg-deb --root-owner-group -Zxz -z4 --build "$pkg" "$deb"
sha256sum "$deb" > "$deb.sha256"
