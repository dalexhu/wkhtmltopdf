#!/bin/bash
# Experimental native build. Run from the project root with the pinned Qt archive.
set -euo pipefail
[[ $(uname -sm) == 'Darwin arm64' ]] || { echo "Run on Apple Silicon without Rosetta" >&2; exit 1; }
src="$PWD"
export MACOSX_DEPLOYMENT_TARGET=13.0
archive=${1:?Pass the pinned Qt source archive}
ssl=${OPENSSL_PREFIX:-$(brew --prefix openssl@3)}
jobs=${JOBS:-8}
[[ $(shasum -a 256 "$archive" | awk '{print $1}') == $(awk '{print $1}' packaging/source/qt.sha256) ]]
build=$(mktemp -d /tmp/wkhtmltox-arm64.XXXXXX)
echo "Build directory $build"
mkdir "$build/qt"
tar xzf "$archive" --strip-components=1 -C "$build/qt"
unset GIT_DIR GIT_WORK_TREE
cd "$build"
git apply --directory=qt "$src/packaging/source/qt.rendering.patch"
git apply --directory=qt "$src/packaging/source/macos-qt.patch"
(
  cd qt
  read -ra flags < "$src/packaging/source/qt.flags"
  # These variables replace the mkspec flags that the application build uses.
  keep_null_checks=-fno-delete-null-pointer-checks
  export MAKEFLAGS="-j$jobs" CFLAGS="-w $keep_null_checks"
  export CXXFLAGS="-w -Wno-c++11-narrowing $keep_null_checks"
  export OPENSSL_LIBS="-L$ssl/lib -lssl -lcrypto"
  ./configure -prefix "$PWD" -platform macx-g++ -arch arm64 "${flags[@]/-system-lib/-qt-lib}" \
    -no-javascript-jit -no-pch -openssl-linked -I "$ssl/include" -L "$ssl/lib"
  grep -q 'openssl-linked' mkspecs/qconfig.pri
  make -j"$jobs"
  test -s lib/libQtWebKit.a
)
mkdir app
cd app
../qt/bin/qmake "$src/wkhtmltopdf.pro"
make -j"$jobs"
for tool in wkhtmltopdf wkhtmltoimage; do
  lipo -verify_arch arm64 "bin/$tool"
  "bin/$tool" --version
done
