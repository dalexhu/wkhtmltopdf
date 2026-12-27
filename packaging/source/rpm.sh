#!/bin/bash
set -euo pipefail
build=${BUILD_DIR:-/build}
version=$(cat VERSION)
arch=$(uname -m)
target=el$(rpm -E '%{rhel}')
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/wk.spec" <<SPEC
Name: wkhtmltox
Version: $version
Release: 0.1.dev1.$target
Epoch: 1
Summary: HTML to PDF and image tools with patched Qt (development build)
License: LGPL-3.0-only
URL: https://github.com/dalexhu/wkhtmltopdf
Requires: fontconfig, dejavu-sans-fonts, ca-certificates
Conflicts: wkhtmltopdf
%global debug_package %{nil}
%description
Includes libwkhtmltox and its C headers. Use only with trusted inputs.
%install
mkdir -p %{buildroot}/usr
cp -a "$build/dist/usr/local/." %{buildroot}/usr/
mv %{buildroot}/usr/lib %{buildroot}%{_libdir}
install -Dm644 "$PWD/LICENSE" %{buildroot}/usr/share/licenses/wkhtmltox/LICENSE
%files
/usr/bin/wkhtmlto*
%{_libdir}/libwkhtmltox.so*
/usr/include/wkhtmltox
/usr/share/man/man1/wkhtmlto*
%license /usr/share/licenses/wkhtmltox/LICENSE
SPEC
rpmbuild --define "_topdir $tmp/rpm" -bb "$tmp/wk.spec"
cd "$build"
pkg="wkhtmltox-$version-0.1.dev1.$target.$arch.rpm"
cp "$tmp/rpm/RPMS/$arch/$pkg" .
sha256sum "$pkg" > "$pkg.sha256"
