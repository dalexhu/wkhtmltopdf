# Upstream review for 0.12.6.2

Compared local `9dfb00f` with [master](https://github.com/wkhtmltopdf/wkhtmltopdf/tree/024b2b2) and [stable](https://github.com/wkhtmltopdf/wkhtmltopdf/tree/c61ecde). Stable is already an ancestor. Of 31 master-only commits, 11 touch src/. Six were already backported (see [build notes](README.md)), four are help fixes included here (`b077b28`, `5b26acc`, `ac9a713`, `ace5f97`), and `97b8bb8` requires macOS install-name testing. Leave upstream downloads, site content, legacy CI, version bump and submodule pointer changes out. Keep the fork's callback exports, URL filtering and legacy setting alias.

The Qt pin `4b62911` combines the stable compiler fixes with the three rendering changes from wk_4.8.7. The 0.13 and merge-0.13 experiments concern Qt5 builds. Keep mingw-shared-build and plain-c-dll as Windows references. The 0.12.1.x branch predates the baseline.

## Open pull requests

Triage covers the [23 application PRs](https://github.com/wkhtmltopdf/wkhtmltopdf/pulls) and [five Qt PRs](https://github.com/wkhtmltopdf/qt/pulls) open at review time. Only cases with results below were run. Other entries are scope or source reviews.

| Application PR | Decision |
| --- | --- |
| [3707](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/3707) | Apply `11e245c`. The previous PDF and image setters rejected all three media policies. Test both round trips and actual PDF error reporting for a missing SVG. |
| [5075](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/5075) | Take the two null checks only. Omitting the optional status pointer crashed the old parser on invalid input. Test invalid policies and out-of-range ports with and without a status pointer. |
| 3817, 4892, 5101 | Take remaining page-size and example wording from 3817. Skip broad capitalization churn and speculative diagnosis of late requests. |
| 4301 | Two documents and two copies already produce ABAB and AABB. Add order checks, keep printer lifetime unchanged. |
| 5273, 4412, 2957 | Test URL encoding, Unicode anchors and duplicate names together before changing lookup or DOM content. |
| 5082, 5031, 5023 | Require failure-mode tests for network policies, denied replies and stdout fallback. A path permission check alone cannot prove a pipe will work. |
| 5050 | Keep diagnostics off stdout to protect binary output. |
| 5193, 3692, 4439, 3853, 5001, 4065 | Defer layout and numbering changes until multi-document cover, TOC, unit and page-count fixtures exist. |
| 4629, 1848 | Require matching Qt forms support and PDF field validation. |
| 4259, 2858 | Separate features or broad platform changes outside maintenance scope. |

Qt 43 and 7 depend on the corresponding form work. Qt 47 needs independent review of character mapping and extraction. No Qt change was included.

## Isolated experiments

Debian 13 ARM64, GCC 12, Qt `4b62911`. Each variant was linked separately. Run the following in a Linux build container with Python 3.9+ and poppler-utils, passing paths to the baseline and experimental binaries. The probes use local inputs only. Timings are observations on one machine, not CI thresholds.

~~~sh
python3 packaging/source/probes.py event_loop "$base" "$hangs"
python3 packaging/source/probes.py tables "$base" "$table"
python3 packaging/source/probes.py images "$base" "$compress"
~~~

* [fix-hangs](https://github.com/wkhtmltopdf/wkhtmltopdf/commit/9fa4695) with the spelling of conversionDone updated. Both completed 20 conversions with a 200 ms delay. Median wall time went from 234 to 216 ms but CPU time rose from 29 to 211 ms. The polling loop consumes CPU during waits. No hang reproduced in this sample. Keep the blocking loop until a reproducer is available.
* [Qt 36](https://github.com/wkhtmltopdf/qt/pull/36) at `483070d`, RenderTableSection.cpp only. The unrelated Canvas hunk does not apply. Baseline page starts were rows 1/10/19. The patch produced 1/4/13 for always on row 4 and 1/9/18 for avoid on row 10. Both retained all 21 rows. A final row spanning three rows caused SIGSEGV only with the patch. The new code dereferences row renderers without checking for empty grid entries. Keep the crash fixture in regression.py.
* [Qt 28](https://github.com/wkhtmltopdf/qt/pull/28) at `2bc2c1c` needed std::min to compile. Three runs per 2560 × 1800 PNG, median CPU and peak RSS below. PDF lengths and SHA-256 of the 72 DPI raster matched across variants. The optimization changes buffer allocation and retry behavior. Test inputs above the 10 MiB compressed buffer boundary, grayscale, transparency and repeated images before adoption.

| Image | CPU ms, base → patch | Peak RSS KiB, base → patch | PDF bytes |
| --- | --- | --- | --- |
| Solid | 79 → 80 | 70,860 → 73,908 | 14,998 |
| Seeded noise | 246 → 122 | 116,028 → 107,920 | 5,043,400 |

## Follow-up on Qt 36 and 28

The [local patch](qt.rendering.patch) replaces the experimental hunks without changing the Qt gitlink. The row layout treats implicit rows as group boundaries. An avoid group that cannot fit on a page falls back to ordinary pagination. The Debian 13 ARM64 comparison retained all 21 rows for the normal, forced, avoided and trailing-span cases. The patched page starts were respectively 1/10/19, 1/4/13, 1/9/18 and 1/10/19. The regression suite also exercises chained and oversized groups.

Image selection only needs to know if deflate beats the current best size. The trial buffer now uses the lesser of compressBound and the current best minus one. Output compression remains unchanged. Fixture generation runs separately from measurement. Across three local runs per input, PDF lengths and 72 DPI raster hashes matched the unmodified build. Results are machine-specific.

| PNG | Median CPU ms, base → patched | Median peak RSS KiB, base → patched |
| --- | --- | --- |
| Solid | 79 → 79 | 70,840 → 70,692 |
| Seeded noise | 244 → 122 | 116,432 → 107,876 |
| Noise 4096 × 3072 | 643 → 315 | 249,948 → 226,376 |
| Grayscale output | 182 → 185 | 93,288 → 93,088 |
| Alpha | 99 → 99 | 75,568 → 75,156 |
| Repeated | 241 → 123 | 115,980 → 107,820 |

## Follow-up on character mapping, network policies and links

* [Qt #47](https://github.com/wkhtmltopdf/qt/pull/47) motivated registering new glyphs in font order within each text run. The local implementation sorts glyph/index pairs once and paints in visual order, keeping existing subset IDs and the synthesized-bold pass intact. It does not guarantee document-wide sorting or safe redaction.
* Some CJK fonts map a Kangxi radical and its corresponding unified ideograph to the same glyph. The reverse map now prefers the ideograph when the radical decomposes to that exact character. A shared glyph still has only one ToUnicode mapping, so intentional use of the radical can extract as the ideograph. Debian package tests install Noto CJK for this case.
* [#5082](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/5082) and [#5031](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/5031) are adapted together. A denied file returns a local 403 reply without opening it. The original URL keeps its extension for media policy selection. Track the main request through redirects because WebKit can report a successful load for an HTTP error response containing HTML. Skipping a failed subresource must not discard the containing document.
* [#5273](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/5273) and [#4412](https://github.com/wkhtmltopdf/wkhtmltopdf/pull/4412) are adapted using UTF-8 URL parsing and exact DOM attribute comparisons. Prefer the first matching ID, then an anchor name, then other named elements for compatibility. Tests exercise encoded separators, quotes, literal percent signs, Unicode, cross-document destinations and TOC page references. No text is inserted into empty anchors.
