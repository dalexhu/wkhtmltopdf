#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
version=${1:?version without v}
arch=${2:?amd64 or arm64}
[[ $version =~ ^0\.12\.6-compat\.[0-9]+$ && $arch =~ ^(amd64|arm64)$ ]] || exit 2
url="https://github.com/dalexhu/wkhtmltopdf/releases/download/v$version"
file="wkhtmltox_0.12.6.1-${version##*.}.trixie_$arch.deb"
mkdir -p packages
(
  cd packages
  curl -fsSL --retry 3 "$url/$file" -o "$file.tmp"
  curl -fsSL --retry 3 "$url/SHA256SUMS" | awk -v f="$file" '$2==f {print $1 "  " f ".tmp"}' | shasum -a 256 -c -
  mv "$file.tmp" "$file"
)
for variant in standard cjk; do
  docker buildx build --load --platform "linux/$arch" --target "$variant" \
    --build-arg VERSION="$version" --provenance=false \
    -t "wkhtmltopdf-local:$version-$arch-$variant" .
done
