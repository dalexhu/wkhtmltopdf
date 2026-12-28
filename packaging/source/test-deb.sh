#!/bin/bash
# Run only in a disposable Debian or Ubuntu container with /build mounted read-only.
set -euo pipefail
if [[ ! -f /.dockerenv ]] || dpkg-query -W wkhtmltox &>/dev/null; then
  echo "Use a fresh Debian or Ubuntu Docker container without wkhtmltox." >&2
  exit 1
fi
. /etc/os-release
arch=$(dpkg --print-architecture)
deb="wkhtmltox_$(cat VERSION)~dev1-1.${VERSION_CODENAME}_${arch}.deb"
(cd /build && sha256sum -c "$deb.sha256")
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends "/build/$deb"
unset LD_LIBRARY_PATH
for tool in wkhtmltopdf wkhtmltoimage; do
  [[ $(command -v "$tool") == "/usr/bin/$tool" ]]
  "$tool" --version | grep -F "$(cat VERSION) (with patched qt)"
done
wkhtmltopdf -q docker/tests/basic.html /tmp/basic.pdf
wkhtmltoimage -q docker/tests/basic.html /tmp/basic.png
test -s /tmp/basic.pdf
test -s /tmp/basic.png
ldconfig -p | grep -F 'libwkhtmltox.so.0 '
apt-get install -y --no-install-recommends gcc libc6-dev file python3 poppler-utils
if [[ $ID == debian ]]; then
  apt-get install -y --no-install-recommends fonts-noto-cjk
  export WK_TEST_CJK=1
fi
bash packaging/source/check.sh --installed
if [[ $ID == debian ]]; then
  bash packaging/source/stress.sh /usr/bin/wkhtmltopdf 2 3
fi
dpkg --purge wkhtmltox
for path in /usr/bin/wkhtmlto{pdf,image} /usr/lib/libwkhtmltox.so* /usr/include/wkhtmltox; do
  [[ ! -e $path && ! -L $path ]]
done
