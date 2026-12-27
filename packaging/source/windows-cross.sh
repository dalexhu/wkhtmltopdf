#!/bin/bash
# Run inside a clean Debian 12 container with the prepared source at /src.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
jobs=${JOBS:-$(nproc)}
apt-get update -qq
apt-get install -y --no-install-recommends g++ make perl python3 git file curl \
  ca-certificates g++-mingw-w64-x86-64-posix
cross=x86_64-w64-mingw32-
cd /build
# MinGW hides gesture declarations at Qt 4's default WINVER of 0x500.
sed -i 's/^#define WINVER 0x500$/#define WINVER 0x0601/' /src/qt/src/corelib/global/qt_windows.h
# MinGW may declare the message ID and gesture types independently.
sed -i '/^#  define WM_GESTURE 0x0119$/a #endif\n#ifndef GID_BEGIN' /src/qt/src/gui/kernel/qapplication_p.h
if [[ ! -f qt/lib/libQtWebKit.a ]]; then
  curl -fsSL --retry 3 https://deb.debian.org/debian-security/pool/updates/main/o/openssl/openssl_3.0.22.orig.tar.gz -o ssl.tar.gz
  echo '67ebca7e50d17383028045486653492195b83db95f8558709701bb47b5c1ef81  ssl.tar.gz' | sha256sum -c -
  tar xzf ssl.tar.gz
  (
    cd openssl-3.0.22
    ./Configure mingw64 --cross-compile-prefix="$cross" --prefix=/build/ssl no-shared no-tests no-module
    make -j"$jobs" build_sw
    make install_dev
    cp LICENSE.txt /build/ssl/LICENSE.txt
  )
  mkdir -p qt
  (
    cd qt
    read -ra common < /src/packaging/source/qt.flags
    export CFLAGS=-w CXXFLAGS=-w
    export OPENSSL_LIBS="-L/build/ssl/lib64 -L/build/ssl/lib -lssl -lcrypto -lcrypt32 -lws2_32 -ladvapi32 -lbcrypt"
    /src/qt/configure "${common[@]/-system-/-qt-}" -silent -openssl-linked -no-reduce-exports \
      -no-rpath -no-pch -no-javascript-jit -xplatform win32-g++-4.6 \
      -device-option CROSS_COMPILE="$cross" -I /build/ssl/include -prefix /build/qt
    make -j"$jobs"
    test -s lib/libQtWebKit.a
  )
fi
qt/bin/qmake -set CROSS_COMPILE "$cross"
cd /src
JOBS="$jobs" bash packaging/source/app.sh
root=/build/dist/usr/local
for exe in wkhtmltopdf.exe wkhtmltoimage.exe wkhtmltox.dll; do
  file "$root/bin/$exe" | grep -F 'x86-64'
  "${cross}objdump" -p "$root/bin/$exe" | grep 'DLL Name'
done
test -s "$root/bin/libwkhtmltox.a"
test -s "$root/include/wkhtmltox/pdf.h"
cp LICENSE "$root/"
mkdir -p "$root/licenses"
cp qt/LICENSE.LGPL* qt/LGPL_EXCEPTION.txt "$root/licenses/"
cp qt/src/3rdparty/webkit/Source/{WebCore/LICENSE-*,JavaScriptCore/COPYING.LIB} "$root/licenses/"
cp qt/src/3rdparty/libpng/LICENSE "$root/licenses/libpng.txt"
cp qt/src/3rdparty/libjpeg/README "$root/licenses/libjpeg.txt"
cp qt/src/3rdparty/zlib/README "$root/licenses/zlib.txt"
cp /build/ssl/LICENSE.txt "$root/licenses/OpenSSL.txt"
