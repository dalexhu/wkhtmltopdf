#!/bin/bash
# Run as root in a clean target container, from the repository root.
set -euo pipefail
target=${1:?target}
out=$PWD/dist
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp LICENSE packaging/upstream.sha256 "$tmp/"
cd "$tmp"
arch=$(uname -m)
case "$arch" in
  x86_64) deb_arch=amd64; machine=62 ;;
  aarch64) deb_arch=arm64; machine=183 ;;
  *) echo "Unsupported architecture: $arch" >&2; exit 2 ;;
esac
if [[ -n ${2:-} && $2 != "$arch" ]]; then
  echo "Expected $2, found $arch" >&2
  exit 2
fi
case $target in
  trixie) input=wkhtmltox_0.12.6.1-3.bookworm_${deb_arch}.deb ;;
  noble|resolute) input=wkhtmltox_0.12.6.1-3.jammy_${deb_arch}.deb ;;
  el9|el10) input=wkhtmltox-0.12.6.1-3.almalinux9.$arch.rpm ;;
  *) exit 2 ;;
esac

fetch() {
  curl --retry 3 -fsSL "https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6.1-3/$input" -o "$input"
  awk -v name="$input" '$2 == name' upstream.sha256 | sha256sum -c -
}
if [[ $input == *.deb ]]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates curl
  fetch
  [[ $(dpkg-deb -f "$input" Architecture) == "$deb_arch" ]]
  dpkg-deb -R "$input" pkg
  sed -i -e "s/^Version:.*/Version: 1:0.12.6.1-5.$target/" \
    -e 's/libpng16-16,/libpng16-16t64,/' -e 's/libssl3,/libssl3t64,/' \
    -e 's/xfonts-75dpi, xfonts-base/fonts-dejavu-core/' \
    -e 's/^Vendor:.*/Vendor: dalexhu/' \
    -e 's/^Maintainer:.*/Maintainer: dalexhu <216039690+dalexhu@users.noreply.github.com>/' \
    -e 's|^Homepage:.*|Homepage: https://github.com/dalexhu/wkhtmltopdf|' pkg/DEBIAN/control
  install -Dm644 LICENSE pkg/usr/share/doc/wkhtmltox/copyright
  (cd pkg && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
  file=wkhtmltox_0.12.6.1-5.${target}_${deb_arch}.deb
  dpkg-deb -Zxz -z4 --build pkg "$file"
  apt-get install -y --no-install-recommends "./$file"
else
  dnf -qy install rpm-build cpio
  fetch
  [[ $(rpm -qp --qf '%{ARCH}' "$input") == "$arch" ]]
  mkdir payload
  rpm2cpio "$input" | (cd payload && cpio -idm './usr/local/*')
  cat > wk.spec <<SPEC
Name: wkhtmltox
Version: 0.12.6.1
Release: 5.$target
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
  file=wkhtmltox-0.12.6.1-5.$target.$arch.rpm
  cp rpm/RPMS/"$arch"/"$file" .
  dnf -y install "./$file"
fi
export PATH=/usr/local/bin:$PATH
# ELF e_machine at byte 18 distinguishes native binaries from emulated ones.
for binary in /usr/local/bin/wkhtmlto{pdf,image} /usr/local/lib/libwkhtmltox.so; do
  actual=$(od -An -tu2 -j18 -N2 "$binary")
  echo "$binary: ELF machine $actual (expected $machine for $arch)"
  [[ $actual -eq $machine ]]
done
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
