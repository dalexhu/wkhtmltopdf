#!/usr/bin/env bash
set -euo pipefail
version=${1:?version without v}
[[ $version =~ ^0\.12\.6-compat\.[0-9]+$ ]] || exit 2
repo=dalexhu/wkhtmltopdf
release="$version-r3"
identity="https://github.com/$GITHUB_WORKFLOW_REF"
for variant in standard cjk; do
  suffix=
  if [[ $variant == cjk ]]; then suffix=-cjk; fi
  tag="$repo:$release$suffix"
  if docker buildx imagetools inspect "$tag" >/dev/null 2>&1; then
    echo "$tag is already published" >&2; exit 1
  fi
  digest=$(python3 docker/oci.py "$variant" amd64 arm64)
  ref="$repo@$digest"
  skopeo copy --all --preserve-digests "oci:$variant:bundle" "docker://$repo:staging-$GITHUB_RUN_ID$suffix"
  cosign sign --yes "$ref"
  # Docker Hub may take a few seconds to expose a new OCI referrer.
  for delay in 2 4 8 16 32; do
    sleep "$delay"
    if cosign verify --certificate-identity "$identity" \
        --certificate-oidc-issuer https://token.actions.githubusercontent.com "$ref" > /dev/null; then
      break
    fi
    if [[ $delay == 32 ]]; then exit 1; fi
  done
  echo "$ref" > "$variant.ref"
done
for variant in standard cjk; do
  suffix=
  if [[ $variant == cjk ]]; then suffix=-cjk; fi
  ref=$(cat "$variant.ref")
  docker buildx imagetools create -t "$repo:$release$suffix" -t "$repo:latest$suffix" "$ref"
  for tag in "$release$suffix" "latest$suffix"; do
    [[ $(docker buildx imagetools inspect "$repo:$tag" --format '{{.Manifest.Digest}}') == "${ref#*@}" ]]
  done
done
