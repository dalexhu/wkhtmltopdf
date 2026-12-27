#!/bin/bash
set -euo pipefail
src=$PWD
build=${BUILD_DIR:-/build}
mkdir -p "$build/qt"
cd "$build/qt"
export CFLAGS=-w CXXFLAGS=-w
if [[ ! -f .configured ]]; then
  read -ra flags <<< "$(tr '\n' ' ' < "$src/packaging/source/qt.flags")"
  configure="$src/qt/configure"
  if [[ $(g++ -dumpversion) == 14 ]]; then
    # Qt 4 silently disables WebKit for unknown GCC versions. Keep the
    # generated script beside configure so Qt resolves its source directory.
    configure=$(mktemp "$src/qt/configure-gcc14.XXXXXX")
    trap 'rm -f "$configure"' EXIT
    sed 's/12[*]|11[*]|10[*]/14*|12*|11*|10*/g' "$src/qt/configure" > "$configure"
    chmod +x "$configure"
  fi
  "$configure" "${flags[@]}" -prefix "$PWD"
  if grep -q '^#define QT_NO_WEBKIT' src/corelib/global/qconfig.h; then
    echo "Qt configure disabled WebKit" >&2
    exit 1
  fi
  touch .configured
fi
make -j"${JOBS:-$(nproc)}"
test -s lib/libQtWebKit.a
