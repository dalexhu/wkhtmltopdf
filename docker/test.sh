#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
arch=${1:?architecture}
image=${2:?image}
variant=${3:?variant}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
run=(docker run --rm --platform "linux/$arch" --network none --read-only --tmpfs /tmp -v "$PWD/tests:/data:ro")
"${run[@]}" --entrypoint sh "$image" -ec 'test "$(id -u)" = 10001 && test "$(dpkg --print-architecture)" = "$1"' sh "$arch"
"${run[@]}" "$image" --version | grep -F "$(cat ../VERSION) (with patched qt)"
"${run[@]}" --entrypoint /usr/local/bin/wkhtmltoimage "$image" --version
"${run[@]}" "$image" -q --header-center Header --footer-center 'Page [page] of [topage]' basic.html second.html - > "$tmp/test.pdf"
pdfinfo "$tmp/test.pdf" | grep -E '^Pages: +2$'
pdftotext "$tmp/test.pdf" "$tmp/text"
for item in Header 'Report A' 'Report B' 'Page 1 of 2' 'Page 2 of 2'; do grep -F "$item" "$tmp/text"; done
"${run[@]}" --entrypoint wkhtmltoimage "$image" -q --format png basic.html - > "$tmp/test.png"
file "$tmp/test.png" | grep 'PNG image'
"${run[@]}" "$image" -q emoji.html - > "$tmp/emoji.pdf"
pdffonts "$tmp/emoji.pdf" | grep 'NotoEmoji'
pdftotext "$tmp/emoji.pdf" - | grep -F '✅'
# The emoji font has digits too. Ordinary text must not use it.
"${run[@]}" "$image" -q digits.html - > "$tmp/digits.pdf"
if pdffonts "$tmp/digits.pdf" | grep 'NotoEmoji'; then exit 1; fi
if [[ $variant == cjk ]]; then
  "${run[@]}" "$image" -q chinese.html - > "$tmp/cjk.pdf"
  pdffonts "$tmp/cjk.pdf" | grep 'NotoSansCJK'
  pdftotext "$tmp/cjk.pdf" - | tr -d '[:space:]' | grep -F '监测报表123.45mm'
fi
