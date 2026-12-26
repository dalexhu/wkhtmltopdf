#!/bin/bash
set -euo pipefail
src=$PWD
build=${BUILD_DIR:-/build}
mkdir -p "$build/qt"
cd "$build/qt"
export CFLAGS=-w CXXFLAGS=-w
if [[ ! -f .configured ]]; then
  read -ra flags <<< "$(tr '\n' ' ' < "$src/packaging/source/qt.flags")"
  "$src/qt/configure" "${flags[@]}" -prefix "$PWD"
  touch .configured
fi
make -j"${JOBS:-$(nproc)}"
