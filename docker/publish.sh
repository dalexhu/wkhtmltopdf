#!/usr/bin/env bash
# Publish the four tested local images as two multi-platform indexes.
set -euo pipefail
version=${1:?version without v}
[[ $version =~ ^0\.12\.6-compat\.[0-9]+$ ]] || exit 2
repo=dalexhu/wkhtmltopdf
# Raise this when the image changes but the packages don't, so that a published version tag keeps its content.
release="$version-r2"
if docker buildx imagetools inspect "$repo:$release" >/dev/null 2>&1; then
  echo "$repo:$release is already published" >&2; exit 1
fi
for variant in standard cjk; do
  suffix=
  if [[ $variant == cjk ]]; then suffix=-cjk; fi
  sources=()
  for arch in amd64 arm64; do
    tag="$repo:$release$suffix-$arch"
    docker tag "wkhtmltopdf-local:$version-$arch-$variant" "$tag"
    docker push "$tag"
    digest=$(docker buildx imagetools inspect "$tag" --format '{{.Manifest.Digest}}')
    [[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
    sources+=("$repo@$digest")
  done
  docker buildx imagetools create -t "$repo:$release$suffix" "${sources[@]}"
done
for suffix in '' -cjk; do
  docker buildx imagetools create -t "$repo:latest$suffix" "$repo:$release$suffix"
done
