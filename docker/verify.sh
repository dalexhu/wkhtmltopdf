#!/usr/bin/env bash
# Resolve once and verify the index, then inspect its platform attestations.
set -euo pipefail
tag=${1:?image tag}
ref=${2:?expected GitHub ref, e.g. refs/heads/packaging-0.12.6}
repo=dalexhu/wkhtmltopdf
digest=$(docker buildx imagetools inspect "$repo:$tag" --format '{{.Manifest.Digest}}')
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
image="$repo@$digest"
cosign verify --certificate-identity "https://github.com/dalexhu/wkhtmltopdf/.github/workflows/docker.yml@$ref" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$image" >/dev/null
for arch in amd64 arm64; do
  docker buildx imagetools inspect "$image" --format '{{json .SBOM}}' |
    jq -e --arg arch "linux/$arch" '.[$arch].SPDX.packages | any(.name == "wkhtmltox")' >/dev/null
  docker buildx imagetools inspect "$image" --format '{{json .Provenance}}' |
    jq -e --arg arch "linux/$arch" '.[$arch] | type == "object" and length > 0' >/dev/null
  echo "$arch: SBOM and provenance present" >&2
done
echo "$image"
