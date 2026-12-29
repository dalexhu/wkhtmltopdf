#!/usr/bin/env bash
# Run on Linux with Poppler, coreutils and a CJK font. The CLI may be a wrapper.
set -euo pipefail
export LC_ALL=C.UTF-8
tool=$(command -v "${1:-wkhtmltopdf}")
workers=${2:-8}
duration=${3:-7200}
[[ $workers =~ ^[1-9][0-9]*$ && $duration =~ ^[1-9][0-9]*$ ]] || exit 2
for dep in timeout pdfinfo pdftotext awk grep; do command -v "$dep" >/dev/null; done
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
render() {
    local base="$work/$1" marker="R${round}W$1"
    printf '<meta charset="utf-8"><p>%s 水位监测</p><p style="page-break-before:always">Report B</p>\n' "$marker" >"$base.html"
    rm -f "$base.pdf"
    timeout -k 10 120 "$tool" "$base.html" "$base.pdf" >"$base.log" 2>&1 || {
        cat "$base.log" >&2
        return 1
    }
    pdfinfo "$base.pdf" | awk '/^Pages:/ {pages=$2} END {exit pages != 2}'
    pdftotext "$base.pdf" - | tr -d '[:space:]' | grep -Fx "${marker}水位监测ReportB" >/dev/null
}
start=$SECONDS
round=0
echo 'round elapsed_seconds completed available_kib'
while (( SECONDS - start < duration || round == 0 )); do
    ((++round))
    pids=()
    for ((k=1; k<=workers; k++)); do
        render "$k" &
        pids+=($!)
    done
    failed=0
    for pid in "${pids[@]}"; do
        wait "$pid" || failed=1
    done
    if ((failed)); then echo "Failed round $round" >&2; exit 1; fi
    available=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
    test -n "$available"
    echo "$round $((SECONDS-start)) $((round*workers)) $available"
done
