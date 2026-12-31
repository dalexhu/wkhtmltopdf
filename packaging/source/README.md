# Source builds · 源码构建

The [source workflow](../../.github/workflows/source.yml) builds patched Qt, WebKit, libwkhtmltox and both tools on native AMD64 and ARM64 runners. It also builds and tests the Docker images from the Debian 13 package, and retains the artifacts for seven days. It never publishes releases or Docker images.

[源码流水线](../../.github/workflows/source.yml)在原生 AMD64 和 ARM64 环境内编译带补丁的 Qt、WebKit、libwkhtmltox 和两个命令行工具。流水线还会用 Debian 13 安装包构建并测试 Docker 镜像。产物保留七天，不会发布正式版本或推送镜像。

| Target · 目标 | Docker image · 镜像 | Package · 安装包 | Compiler · 编译器 |
| --- | --- | --- | --- |
| trixie | `debian:13` | DEB | GCC 12 |
| noble | `ubuntu:24.04` | DEB | GCC 12 |
| resolute | `ubuntu:26.04` | DEB | GCC 12 |
| el9 | `almalinux:9` | RPM | GCC 11 |
| el10 | `almalinux:10` | RPM | GCC 14 |

## Build Linux packages locally · 本机构建 Linux 安装包

Run from a fresh clone on either architecture with Git and Docker installed. The build uses a disposable container and a fresh build directory. Allow network access for source and package downloads. Regression fixtures use temporary files and a loopback HTTP server.

在安装了 Git 和 Docker 的主机上执行以下命令。容器退出后自动清理，构建产物保存在新建的临时目录中。下载源码和安装依赖需要联网，回归测试只使用临时文件和本地回环 HTTP 服务。

```sh
git clone --branch source-0.12.6.2 --recurse-submodules https://github.com/dalexhu/wkhtmltopdf.git
cd wkhtmltopdf
image=debian:13  # Choose one image from the table above
case "$image" in
  almalinux:*) format=rpm; deps=deps-rpm ;;
  *) format=deb; deps=deps ;;
esac
out=$(mktemp -d)
mkdir "$out/qt-src"
git -C qt archive HEAD | tar xf - -C "$out/qt-src"
(cd "$out/qt-src" && git apply -) < packaging/source/qt.rendering.patch
docker run --rm -v "$PWD:/src:ro" -v "$out/qt-src:/src/qt" -v "$out:/build" \
  -w /src -e JOBS=4 -e format="$format" -e deps="$deps" "$image" bash -ec '
    bash "packaging/source/$deps.sh"
    bash packaging/source/qt.sh
    bash packaging/source/app.sh
    bash packaging/source/check.sh
    bash "packaging/source/$format.sh"
  '
ls "$out/dist/usr/local/bin"
docker run --rm -v "$PWD:/src:ro" -v "$out:/build:ro" -w /src \
  "$image" bash "packaging/source/test-$format.sh"
```

The gitlink pins [dalexhu/qt](https://github.com/dalexhu/qt/tree/wk-0.12.6.2). CI downloads that commit as a tarball and verifies [its checksum](qt.sha256). When changing Qt, update both pins and start with an empty build directory.

Qt 版本由 Git 子模块提交锁定。CI 下载该提交对应的源码包并校验 SHA-256。升级 Qt 时需同步更新子模块和校验值，并用空目录重建。

The [rendering patch](qt.rendering.patch) applies to the verified Qt source before compilation. It handles forced and avoided table-row breaks and limits trial compression to candidates smaller than the current best image. Build in a fresh directory when changing it.

[渲染补丁](qt.rendering.patch)在编译前应用于校验后的 Qt 源码副本，支持表格行强制分页与避免分页，并限制图片试压缩的缓冲区大小。更新补丁后请使用新的构建目录。

## Pagination and repeated conversions · 分页与重复转换

The nested table regressions check every caption and the footer after a cell grows during pagination, including cells that share their row with other columns or span rows. Another case places a drawing taller than its fixed-height box near the page end and checks that the whole row moves with it. A third case moves rows with nested tables across a page boundary and checks that they drop the space added at the old position, so their cells stay aligned. On Linux, use the following command for a two-hour test with eight concurrent CLI processes. Install Poppler utilities, GNU coreutils and a CJK font first.

嵌套表格回归用例检查跨页单元格增高后每行标题和表尾是否完整。在 Linux 上安装 Poppler 工具、GNU coreutils 和中文字体后，用以下命令启动 8 路并发、持续两小时的测试。

```bash
bash packaging/source/stress.sh /usr/bin/wkhtmltopdf 8 7200
```

Each process renders a unique two-page Chinese report. The script checks its text and page count, then logs the elapsed seconds, completed conversions and Linux MemAvailable in KiB after each batch. Run on an isolated host to limit interference. This measures repeated CLI invocations, not memory retention within a long-lived library process.

每个进程转换带独立标识的两页中文报表。脚本检查文字和页数，每轮记录累计秒数、完成次数和系统可用内存（KiB）。建议在独立环境运行。该测试覆盖重复启动命令行进程，无法判断常驻进程调用动态库时的内存增长。

A final table row that fits exactly no longer reserves space for another row. For normal horizontal documents, the print layout also checks whether only the bottom body margin extends onto the last sheet. The regression suite covers positioned text, forced breaks and painted blocks without text.

表格末行恰好排满页面时，不再为下一行预留空间。普通横排文档还会检查是否只有正文下边距延伸到最后一页。回归测试涵盖定位文字、强制分页和无文字的色块。

When comparing archived reports, restore the original images, fonts, page size and orientation first. Compare text and image counts on each page before tuning `--zoom` for an individual template. Equal page totals alone can hide a shifted row.

复核历史报表时，先恢复图片、字体、纸型和方向，再逐页比较文字与图片数量。必要时单独调整模板的 `--zoom` 参数。总页数相同仍可能有表格行跨页错位。

The [Linux C API test](pdf_lifetime.c) reuses one process for 56 conversions. It measures resident memory growth after eight warm-up runs against the total size of the remaining PDFs. Keep calling `wkhtmltopdf_destroy_converter` after consuming each result. When the library creates its own Qt application, it now processes deferred deletions before creating the next PDF converter.

The library can be initialized again after `wkhtmltopdf_deinit`, but only from the thread that made the first call. On any other thread `wkhtmltopdf_init` returns 0. Shutdown releases the converters but keeps the Qt application until the process exits, because WebKit cannot recover its element names once Qt has freed them. A host program therefore cannot create its own `QApplication` afterwards, and the library stays loaded after `dlclose` or `FreeLibrary`. The regression suite checks the text and images of every cycle.

[Linux C 接口测试](pdf_lifetime.c)在同一进程中转换 56 次，预热 8 次后比较常驻内存增量与后续 PDF 的总体积。每次读取结果后仍需调用 `wkhtmltopdf_destroy_converter`。由库创建 Qt 应用时，会在创建下一个 PDF 转换器前处理延迟释放的对象。

调用 `wkhtmltopdf_deinit` 后，可以再次初始化，但必须在首次初始化的线程中进行，在其他线程调用 `wkhtmltopdf_init` 会返回 0。关闭时会释放转换器，但 Qt 应用保留到进程退出，因为 Qt 释放相关数据后，WebKit 无法恢复元素名称。因此宿主程序之后不能再创建自己的 `QApplication`，调用 `dlclose` 或 `FreeLibrary` 后动态库也仍保持加载。回归测试会核对每一轮的文字和图片。

For a longer C API test, run `WK_TEST_SOAK=1 bash packaging/source/check.sh` in the Linux build container. The additional `pdf_lifetime --soak` invocation initializes the library once, renders 20,000 synthetic canvas documents and destroys each converter after reading its PDF. It samples process RSS every 128 conversions and at completion. The test fails if any sample grows by 32 MiB or more relative to the first sample. This is a regression budget. Sampling can miss transient peaks and slow leaks.

在 Linux 构建容器中运行 `WK_TEST_SOAK=1 bash packaging/source/check.sh` 可追加 C 接口长测。`pdf_lifetime --soak` 在同一进程中只初始化一次库，连续转换 20,000 份合成画布文档，每次读取 PDF 后销毁转换器。每 128 次和最后一次转换后采样进程常驻内存，任一采样值比首次采样高出 32 MiB 或以上即判定失败。采样可能遗漏瞬时峰值或缓慢泄漏。

With glibc 2.33 or newer, the test also records allocator statistics. The final trim occurs only after library shutdown. Compare the following two runs on the same Linux build to distinguish fixed startup costs from losses that scale with conversion count. Inspect the loss records even when Valgrind exits successfully. Include still-reachable blocks, because a cache can keep every leaked object reachable. Valgrind's allocator changes RSS, so these two diagnostic modes skip the RSS threshold.

glibc 2.33 及以上版本还会记录分配器统计，仅在库关闭后尝试归还空闲页。在同一 Linux 构建上比较下面两次运行，检查泄漏记录是否随转换次数增长。即使 Valgrind 正常退出也要检查日志，包括仍可访问（still reachable）的内存块，因为缓存可能一直引用泄漏的对象。诊断模式下分配器不同，因此跳过 RSS 阈值检查。

```bash
for mode in memcheck-short memcheck; do
  valgrind --smc-check=all-non-file --leak-check=full \
    --show-leak-kinds=all --num-callers=24 \
    --log-file="$mode.log" ./pdf_lifetime "--$mode"
done
```

## Release packages · 发布安装包

After each successful installation test, download `<format>-<target>-<arch>` (e.g. `deb-noble-arm64` or `rpm-el10-amd64`) for the package and its SHA-256 checksum. The separate `source-<target>-<arch>` artifact contains a tarball of the compiled installation tree. The package shares the name `wkhtmltox` with the compatibility build and replaces it.

安装测试通过后，下载对应的 `<格式>-<目标>-<架构>` 产物（如 `deb-noble-arm64`、`rpm-el10-amd64`）即可获得安装包和 SHA-256 校验文件。`source-<目标>-<架构>` 另含编译后的安装目录压缩包。安装包与兼容版同名，安装后会替换现有的 `wkhtmltox`。

The final Docker command checks the checksum, installs the package without recommended extras, renders PDF and PNG, then installs test tools, runs the regression suite and C consumer, and purges the package.

最后一条 Docker 命令先校验文件，仅安装必要依赖并生成 PDF 和 PNG，再安装测试工具、运行回归测试和 C 接口示例，最后卸载并检查文件清理情况。

Once both workflows succeed for the current commit, collect their packages with the Linux and Windows run IDs. The script checks the commit, every package name and checksum, adds the matching application and Qt sources, and writes `SHA256SUMS`. It does not create a tag or a release.

两条流水线在当前提交上都通过后，用 Linux 和 Windows 的运行编号收集安装包。脚本会核对提交、文件名和校验值，加入对应的程序和 Qt 源码，并生成 `SHA256SUMS`，不会创建标签或发布版本。

```bash
bash packaging/source/collect-release.sh <linux-run-id> <windows-run-id> release-0.12.6.4
```

Upload the files to a draft release first. Publishing it starts the [Docker workflow](../../.github/workflows/docker.yml), which downloads the Debian packages from the release.

请先上传到草稿版本。正式发布后会触发 [Docker 流水线](../../.github/workflows/docker.yml)，它从发布页下载 Debian 安装包。

## Windows x64

The [Windows workflow](../../.github/workflows/windows-source.yml) cross-compiles OpenSSL, Qt, WebKit, both tools and the DLL with MinGW-w64 in Debian 12. A Windows Server 2025 job unpacks the portable ZIP, checks the PE architecture and C exports, exercises both media settings, and renders a two-document PDF, a table with a forced page break and trailing rowspan, and a PNG. It also runs the nested table and library restart regressions and checks Unicode paths and text in command-line options. Arguments read with `--read-args-from-stdin` still use the active Windows code page. Download `source-windows-x64` for the tested ZIP and SHA-256 file. The intermediate `windows-cross` artifact is unverified. This job does not publish a release.

[Windows 流水线](../../.github/workflows/windows-source.yml)在 Debian 12 上利用 MinGW-w64 交叉编译 OpenSSL、Qt、WebKit、两个命令行工具和 DLL。Windows Server 2025 运行器解压便携包，检查 x64 架构及 C 导出符号，验证两个媒体错误设置、多文档 PDF、跨行分页和 PNG，并运行嵌套表格和动态库重复初始化的回归测试，检查命令行选项中的 Unicode 路径和文字。通过 `--read-args-from-stdin` 读入的参数仍使用 Windows 当前代码页。请下载验证后的 `source-windows-x64`（ZIP 和 SHA-256），`windows-cross` 是测试前的中间产物。此任务不发布正式版本。

From a fresh checkout without submodules on Linux, use the following commands. Always start with an empty build directory. The Windows build writes into the disposable Qt tree.

在 Linux 上使用未初始化子模块的全新工作副本，执行以下命令。每次使用空的构建目录，Windows 构建会修改临时 Qt 源码。

~~~sh
bash packaging/source/prepare-qt.sh
docker run --rm -v "$PWD:/src:ro" -v "$PWD/qt:/src/qt" -v "$PWD/build:/build" \
  -w /src -e JOBS=4 debian:12 bash packaging/source/windows-cross.sh
ls build/dist/usr/local/bin
~~~

## Backports · 移植记录

[Upstream review and experiments · 上游筛选和对照实验](upstream-review.md)

The C API accepts `load.mediaLoadErrorHandling` for PDF objects and `loadPage.mediaLoadErrorHandling` for image settings. Both default to `ignore` and accept `abort`, `skip` or `ignore`.

C API 的 PDF 对象使用 `load.mediaLoadErrorHandling`，图片全局设置使用 `loadPage.mediaLoadErrorHandling`。两者均支持 `abort`、`skip`、`ignore`，默认值为 `ignore`。

The [0.12.6.1 baseline](https://github.com/dalexhu/wkhtmltopdf/actions/runs/52007261013) uses Qt `c8a8473`. Each upstream change is tracked separately. The Qt fork keeps the stable branch compiler fixes.

以 Qt `c8a8473` 和 0.12.6.1 为基线，保留稳定分支的编译器兼容修复。下表列出上游提交和验证范围。

| Upstream · 上游 | Coverage · 验证范围 |
| --- | --- |
| wkhtmltopdf `9d65474` | HTML header offset at 96 DPI · 页眉高度与正文位置 |
| wkhtmltopdf `d55d42c` | C API smartWidth read/write · 图片智能宽度读写 |
| wkhtmltopdf `7952b0f` + Qt `184c46e` | Print-only image requests and PDF embedding, legacy web.printMediaType alias · 打印样式图片加载、嵌入与旧参数兼容 |
| wkhtmltopdf `b8f9f5e` | CLI log filtering and C callbacks · 日志级别、请求地址脱敏和 C 回调 |
| wkhtmltopdf `f55b76b` | Missing SVG with ignore/abort · SVG 加载失败策略 |
| wkhtmltopdf `7aaa13e` | stdin/stdout temporary HTML cleanup · 标准流转换后清理临时文件 |
| Qt `cb88757` | PDF destination uses page reference · PDF 书签目标引用页面对象 |
| Qt `ccdfd25` | FreeType bitmap font metrics · 位图字体度量修复，尚无稳定复现除零错误的测试用例 |

Use trusted inputs only. The old WebKit engine remains in use. New request debug lines omit URL paths, credentials and queries. Page scripts and existing error messages may still emit sensitive data.

仅处理可信输入。当前仍使用旧版 WebKit。新增的请求调试信息省略路径、凭据和查询参数，页面脚本及已有报错仍可能包含敏感内容。

## Experimental macOS ARM64 build · macOS ARM64 实验构建

Run on Apple Silicon with Apple Clang, Homebrew OpenSSL 3 and the same Qt archive as the Linux workflow. The script checks the pinned digest, uses a fresh build directory and keeps Qt changes private to that directory. The binaries link to the local OpenSSL installation. They are not portable app bundles.

请使用原生 ARM64 终端、Apple Clang、Homebrew OpenSSL 3 和 Linux 流水线使用的同一份 Qt 压缩包。脚本核对 SHA-256 后在新的临时目录内构建，不修改 Qt 子模块。程序动态链接本机的 OpenSSL 3，不能直接当作独立安装包分发。

```bash
bash packaging/source/macos-arm64.sh build/qt.tar.gz
```

Set `BUILD` to the printed build directory. Run from the repository root with Python, PyMuPDF, Poppler and qpdf available.

将 `BUILD` 设为输出的构建目录。确认已安装 Python、PyMuPDF、Poppler 和 qpdf，然后从仓库根目录执行以下检查。

```bash
export PATH="$BUILD/app/bin:$PATH"
export WK_TEST_LIBRARY="$BUILD/app/bin/libwkhtmltox.dylib"
WK_TEST_CJK=1 python3 packaging/source/regression.py
python3 packaging/source/macos-smoke.py "$BUILD/app/bin"
python3 packaging/source/https-smoke.py "$BUILD/app/bin/wkhtmltopdf" "$(brew --prefix openssl@3)/bin/openssl"
```

The smoke test also fails if PDF output queries a printer. macOS keeps a copy of the printer description for each query, so repeated conversions in one process would keep growing.

冒烟测试还会检查输出 PDF 时是否查询打印机。macOS 每次查询都会保留一份打印机描述数据，在同一进程中反复转换时内存会持续增长。

The HTTPS probe uses a temporary self-signed certificate on loopback. It checks both TLS 1.2 and TLS 1.3, including a JavaScript subresource and the resulting PDF text. It does not test certificate trust. The existing loader ignores SSL errors.

HTTPS 测试在本机回环地址使用一次性自签证书，分别验证 TLS 1.2、TLS 1.3、脚本子资源和最终 PDF 文本。现有加载器会忽略 SSL 错误，此测试不验证证书信任。
