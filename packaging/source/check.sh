#!/bin/bash
set -euo pipefail
root=${BUILD_DIR:-/build}/dist/usr/local
version=$(cat VERSION)
if [[ ${1:-} == --installed ]]; then
  root=/usr
  unset LD_LIBRARY_PATH
else
  export PATH=$root/bin:$PATH LD_LIBRARY_PATH=$root/lib
fi
lib=$root/lib
if [[ $root == /usr && -f /etc/redhat-release ]]; then lib=/usr/lib64; fi
arch=$(uname -m)
case $arch in
  x86_64) machine=62 ;;
  aarch64) machine=183 ;;
  *) exit 2 ;;
esac
for binary in "$root"/bin/wkhtmlto{pdf,image} "$lib"/libwkhtmltox.so; do
  file -L "$binary"
  [[ $(od -An -tu2 -j18 -N2 "$binary") -eq $machine ]]
  if ldd "$binary" | grep 'not found'; then exit 1; fi
done
for tool in wkhtmltopdf wkhtmltoimage; do
  "$tool" --version | grep -F "$version (with patched qt)"
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
wkhtmltopdf -q --header-center Header --footer-center 'Page [page] of [topage]' \
  docker/tests/basic.html docker/tests/second.html "$tmp/test.pdf"
pdfinfo "$tmp/test.pdf" | grep -E '^Pages: +2$'
pdftotext "$tmp/test.pdf" "$tmp/text"
for item in Header 'Report A' 'Report B' 'Page 1 of 2' 'Page 2 of 2'; do grep -F "$item" "$tmp/text"; done
wkhtmltoimage -q docker/tests/basic.html "$tmp/test.png"
file "$tmp/test.png" | grep 'PNG image'
python3 packaging/source/regression.py
gcc -Wall -Werror -I"$root/include" packaging/source/callbacks.c -L"$lib" -lwkhtmltox -o "$tmp/callbacks"
timeout 30 "$tmp/callbacks"
gcc -Wall -Werror -I"$root/include" packaging/source/pdf_lifetime.c -L"$lib" -lwkhtmltox -o "$tmp/pdf_lifetime"
timeout 120 "$tmp/pdf_lifetime"
if [[ ${WK_TEST_SOAK:-0} == 1 ]]; then
  timeout 5400 "$tmp/pdf_lifetime" --soak
fi

# Qt headers and static archives are only available in the build container.
if [[ ${1:-} != --installed ]]; then
  qt=${BUILD_DIR:-/build}/qt
  g++ -Isrc/lib -I"$qt/include" -isystem "$qt/include/QtCore" -isystem "$qt/include/QtNetwork" \
    packaging/source/loadsettings.cpp src/lib/loadsettings.cc \
    "$qt/lib/libQtCore.a" -lz -lpthread -ldl -lrt -o "$tmp/parsers"
  "$tmp/parsers"
fi
