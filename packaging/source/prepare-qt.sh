#!/bin/bash
# From the repository root, unpack and patch a disposable Qt source tree.
set -euo pipefail
sha=$(git rev-parse HEAD:qt)
mkdir -p build/qt qt
if [[ -n $(ls -A qt) ]]; then
  echo 'Expected an empty qt directory. Use a checkout without submodules.' >&2
  exit 1
fi
curl --retry 3 -fsSL "https://codeload.github.com/dalexhu/qt/tar.gz/$sha" -o build/qt.tar.gz
sha256sum -c packaging/source/qt.sha256
tar xzf build/qt.tar.gz --strip-components=1 -C qt
git apply --directory=qt packaging/source/qt.rendering.patch
