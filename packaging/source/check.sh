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
arch=$(dpkg --print-architecture)
case $arch in
  amd64) machine=62 ;;
  arm64) machine=183 ;;
  *) exit 2 ;;
esac
for binary in "$root"/bin/wkhtmlto{pdf,image} "$root"/lib/libwkhtmltox.so; do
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
gcc -Wall -Werror -I"$root/include" packaging/source/callbacks.c -L"$root/lib" -lwkhtmltox -o "$tmp/callbacks"
timeout 30 "$tmp/callbacks"
