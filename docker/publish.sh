#!/usr/bin/env bash
# Publish the four tested local images as two multi-platform indexes.
set -euo pipefail
version=${1:?version without v}
[[ $version =~ ^0\.12\.6-compat\.[0-9]+$ ]] || exit 2
repo=dalexhu/wkhtmltopdf
for variant in standard cjk; do
  suffix=
  if [[ $variant == cjk ]]; then suffix=-cjk; fi
  sources=()
  for arch in amd64 arm64; do
    tag="$repo:$version$suffix-$arch"
    docker tag "wkhtmltopdf-local:$version-$arch-$variant" "$tag"
    docker push "$tag"
    digest=$(docker buildx imagetools inspect "$tag" --format '{{.Manifest.Digest}}')
    [[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
    sources+=("$repo@$digest")
  done
  docker buildx imagetools create -t "$repo:$version$suffix" "${sources[@]}"
done
for suffix in '' -cjk; do
  docker buildx imagetools create -t "$repo:latest$suffix" "$repo:$version$suffix"
done
