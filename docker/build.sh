#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
version=${1:?version without v}
arch=${2:?amd64 or arm64}
[[ $version =~ ^0\.12\.6\.[0-9]+$ && $arch =~ ^(amd64|arm64)$ ]] || exit 2
url="https://github.com/dalexhu/wkhtmltopdf/releases/download/v$version"
file="wkhtmltox_$version-1.trixie_$arch.deb"
mkdir -p packages
(
  cd packages
  # Set LOCAL_PACKAGE=1 to test docker/packages/$file before it is released.
  if [[ ${LOCAL_PACKAGE:-0} == 1 ]]; then
    test -f "$file"
  else
    curl -fsSL --retry 3 "$url/$file" -o "$file.tmp"
    curl -fsSL --retry 3 "$url/SHA256SUMS" | awk -v f="$file" '$2==f {print $1 "  " f ".tmp"}' | shasum -a 256 -c -
    mv "$file.tmp" "$file"
  fi
  # Noto Emoji: black outline glyphs. The color font has no outlines, so wkhtmltopdf prints blanks with it.
  curl -fsSL --retry 3 https://registry.npmjs.org/@expo-google-fonts/noto-emoji/-/noto-emoji-0.4.8.tgz -o emoji.tgz
  echo 'a4c8de9ad9282d50b26dc9f01b27a5b0fca065190a6e431a0f20123d817eceda  emoji.tgz' | shasum -a 256 -c -
  tar xzOf emoji.tgz package/400Regular/NotoEmoji_400Regular.ttf > NotoEmoji-Regular.ttf
  tar xzOf emoji.tgz package/LICENSE_FONT > NotoEmoji-LICENSE.txt
  rm emoji.tgz
)
for variant in standard cjk; do
  tag="wkhtmltopdf-local:$version-$arch-$variant"
  args=(--platform "linux/$arch" --target "$variant" --build-arg VERSION="$version" -t "$tag")
  if [[ ${OCI_BUILD:-0} == 1 ]]; then
    dir="$variant-$arch"
    docker buildx build "${args[@]}" --sbom=true --provenance=mode=max \
      --label "org.opencontainers.image.revision=$GITHUB_SHA" \
      --output "type=oci,dest=$dir,tar=false" .
    python3 oci.py "$variant" "$arch"
    skopeo copy --override-arch "$arch" "oci:$dir:bundle" "docker-daemon:$tag"
    tar -cf "../$dir.tar" "$dir"
  else
    docker buildx build "${args[@]}" --load .
  fi
done
