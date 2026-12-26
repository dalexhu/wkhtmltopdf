#!/bin/bash
set -euo pipefail
src=$PWD
build=${BUILD_DIR:-/build}
mkdir -p "$build/app"
cd "$build/app"
"$build/qt/bin/qmake" "$src/wkhtmltopdf.pro" CONFIG+=silent
make -j"${JOBS:-$(nproc)}"
make install INSTALL_ROOT="$build/dist/usr/local"
