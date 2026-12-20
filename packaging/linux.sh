#!/bin/bash
# Run as root in a clean target container, from the repository root.
set -euo pipefail
target=${1:?target}
out=$PWD/dist
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp LICENSE "$tmp/"
cd "$tmp"
case $target in
  trixie)
    input=wkhtmltox_0.12.6.1-3.bookworm_amd64.deb
    hash=98ba0d157b50d36f23bd0dedf4c0aa28c7b0c50fcdcdc54aa5b6bbba81a3941d ;;
  noble|resolute)
    input=wkhtmltox_0.12.6.1-3.jammy_amd64.deb
    hash=4f723b2691ad8638a9df960e0421d346d7315083e3583a334f33362280ddba15 ;;
  el9|el10)
    input=wkhtmltox-0.12.6.1-3.almalinux9.x86_64.rpm
    hash=357a587c82f1c8a5faf78cebb0a387f780ca51db81d9d8350af27e0bc603524b ;;
  *) exit 2 ;;
esac
fetch() {
  curl --retry 3 -fsSL "https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6.1-3/$input" -o "$input"
  echo "$hash  $input" | sha256sum -c -
}
if [[ $input == *.deb ]]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates curl
  fetch
  dpkg-deb -R "$input" pkg
  sed -i -e "s/^Version:.*/Version: 1:0.12.6.1-4.$target/" \
    -e 's/libpng16-16,/libpng16-16t64,/' -e 's/libssl3,/libssl3t64,/' \
    -e 's/xfonts-75dpi, xfonts-base/fonts-dejavu-core/' \
    -e 's/^Vendor:.*/Vendor: dalexhu/' \
    -e 's/^Maintainer:.*/Maintainer: dalexhu <216039690+dalexhu@users.noreply.github.com>/' \
    -e 's|^Homepage:.*|Homepage: https://github.com/dalexhu/wkhtmltopdf|' pkg/DEBIAN/control
  install -Dm644 LICENSE pkg/usr/share/doc/wkhtmltox/copyright
  (cd pkg && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
  file=wkhtmltox_0.12.6.1-4.${target}_amd64.deb
  dpkg-deb -Zxz -z4 --build pkg "$file"
  apt-get install -y --no-install-recommends "./$file"
else
  dnf -qy install rpm-build cpio
  fetch
  mkdir payload
  rpm2cpio "$input" | (cd payload && cpio -idm './usr/local/*')
  cat > wk.spec <<SPEC
Name: wkhtmltox
Version: 0.12.6.1
Release: 4.$target
Epoch: $(rpm -qp --qf '%{EPOCHNUM}' "$input")
Summary: HTML to PDF and image tools with patched Qt
License: LGPL-3.0-only
URL: https://github.com/dalexhu/wkhtmltopdf
Requires: fontconfig, dejavu-sans-fonts, ca-certificates, openssl-libs
%global debug_package %{nil}
%global __os_install_post %{nil}
%description
Compatibility packaging of upstream wkhtmltox with patched Qt.
%install
cp -a $tmp/payload/usr %{buildroot}/
install -Dm644 $tmp/LICENSE %{buildroot}/usr/share/licenses/wkhtmltox/LICENSE
mkdir -p %{buildroot}/etc/ld.so.conf.d
echo /usr/local/lib > %{buildroot}/etc/ld.so.conf.d/wkhtmltox.conf
%post -p /sbin/ldconfig
%postun -p /sbin/ldconfig
%files
/usr/local/bin/wkhtmlto*
/usr/local/lib/libwkhtmltox.so*
/usr/local/include/wkhtmltox
/usr/local/share/man/man1/wkhtmlto*
/usr/share/licenses/wkhtmltox
/etc/ld.so.conf.d/wkhtmltox.conf
SPEC
  rpmbuild --define "_topdir $tmp/rpm" -bb wk.spec
  file=wkhtmltox-0.12.6.1-4.$target.x86_64.rpm
  cp rpm/RPMS/x86_64/"$file" .
  dnf -y install "./$file"
fi
export PATH=/usr/local/bin:$PATH
for tool in wkhtmltopdf wkhtmltoimage; do
  "$tool" --version | grep 'with patched qt'
done
ldd /usr/local/lib/libwkhtmltox.so > libs
if grep 'not found' libs; then exit 1; fi
echo '<html><body>First report</body></html>' > a.html
echo '<html><body>Second report</body></html>' > b.html
wkhtmltopdf -q --header-center ReportHeader --footer-center 'Page [page] of [topage]' a.html b.html report.pdf
wkhtmltoimage -q a.html report.png
test -s report.png
if [[ $input == *.deb ]]; then apt-get install -y -qq poppler-utils; else dnf -qy install poppler-utils; fi
pdfinfo report.pdf | grep -E '^Pages: +2$'
pdftotext report.pdf - | tee report.txt
for item in 'First report' 'Second report' ReportHeader 'Page 1 of 2' 'Page 2 of 2'; do grep -F "$item" report.txt; done
cp "$file" "$out/"
