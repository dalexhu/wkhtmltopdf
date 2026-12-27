#!/bin/bash
set -euo pipefail
if [[ ! -f /.dockerenv ]] || rpm -q wkhtmltox &>/dev/null; then
  echo "Use a fresh AlmaLinux Docker container without wkhtmltox." >&2
  exit 1
fi
pkg="wkhtmltox-$(cat VERSION)-0.1.dev1.el$(rpm -E '%{rhel}').$(uname -m).rpm"
(cd /build && sha256sum -c "$pkg.sha256")
dnf -y --setopt=install_weak_deps=False install "/build/$pkg"
unset LD_LIBRARY_PATH
wkhtmltopdf -q docker/tests/basic.html /tmp/basic.pdf
wkhtmltoimage -q docker/tests/basic.html /tmp/basic.png
test -s /tmp/basic.pdf
test -s /tmp/basic.png
ldconfig -p | grep -F 'libwkhtmltox.so.0 '
dnf -y install gcc file python3 poppler-utils
bash packaging/source/check.sh --installed
rpm -e wkhtmltox
for path in /usr/bin/wkhtmlto{pdf,image} /usr/lib64/libwkhtmltox.so* /usr/include/wkhtmltox; do
  [[ ! -e $path && ! -L $path ]]
done
