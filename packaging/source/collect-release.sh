#!/usr/bin/env bash
# Collect the packages of two successful CI runs of HEAD for a release draft.
# Usage: collect-release.sh <Linux run id> <Windows run id> <new directory>
# This script never creates tags or releases.
set -euo pipefail
linux=${1:?Linux run id}
windows=${2:?Windows run id}
out=${3:?new output directory}
repo=dalexhu/wkhtmltopdf
version=$(cat VERSION)
head=$(git rev-parse HEAD)
git diff --quiet HEAD || { echo "Commit or stash local changes first" >&2; exit 1; }
if [[ -e $out ]]; then echo "$out already exists" >&2; exit 1; fi
check_run() {
  local state
  state=$(gh api "repos/$repo/actions/runs/$1" --jq '"\(.path) \(.head_sha) \(.conclusion)"')
  if [[ $state != "$2 $head success" ]]; then echo "Unexpected run $1: $state" >&2; exit 1; fi
}
check_run "$linux" .github/workflows/source.yml
check_run "$windows" .github/workflows/windows-source.yml
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
gh run download "$linux" -R "$repo" -D "$tmp/linux" -p 'deb-*' -p 'rpm-*'
gh run download "$windows" -R "$repo" -D "$tmp/windows" -n source-windows-x64
files=("windows/wkhtmltox-$version-1.windows-x64.zip")
for arch in amd64 arm64; do
  for target in trixie noble resolute; do
    files+=("linux/deb-$target-$arch/wkhtmltox_$version-1.${target}_$arch.deb")
  done
  rpm_arch=x86_64
  if [[ $arch == arm64 ]]; then rpm_arch=aarch64; fi
  for target in el9 el10; do
    files+=("linux/rpm-$target-$arch/wkhtmltox-$version-1.$target.$rpm_arch.rpm")
  done
done
mkdir -p "$out"
for file in "${files[@]}"; do
  # The Windows checksum file has CRLF line endings.
  (cd "$tmp/$(dirname "$file")" && tr -d '\r' < "$(basename "$file").sha256" | shasum -a 256 -c -)
  cp "$tmp/$file" "$out/"
done
# GitHub's automatic archives omit the Qt submodule.
src="$tmp/wkhtmltox-$version"
mkdir -p "$src/build"
git archive "$head" | tar xf - -C "$src"
curl --retry 3 -fsSL "https://codeload.github.com/dalexhu/qt/tar.gz/$(git rev-parse HEAD:qt)" -o "$src/build/qt.tar.gz"
(cd "$src" && shasum -a 256 -c packaging/source/qt.sha256)
mkdir -p "$src/qt"
tar xzf "$src/build/qt.tar.gz" --strip-components=1 -C "$src/qt"
rm -r "$src/build"
# Python's tarfile leaves out macOS metadata and the local user name.
python3 - "$src" "$out/wkhtmltox-$version-sources.tar.gz" <<'PY'
from pathlib import Path
import sys
import tarfile


def anonymous(entry):
    entry.uid = entry.gid = 0
    entry.uname = entry.gname = ""
    return entry


source = Path(sys.argv[1])
with tarfile.open(sys.argv[2], "w:gz") as archive:
    archive.add(source, source.name, filter=anonymous)
PY
(cd "$out" && shasum -a 256 wkhtmltox* > SHA256SUMS && cat SHA256SUMS)
