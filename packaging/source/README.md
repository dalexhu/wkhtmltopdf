# Source builds · 源码构建

**0.12.6.2 is a development build.** The [source workflow](../../.github/workflows/source.yml) builds patched Qt, WebKit, libwkhtmltox and both tools on native AMD64 and ARM64 runners. It retains test archives for seven days. It never publishes releases or Docker images.

**0.12.6.2 仍在开发中。** [源码流水线](../../.github/workflows/source.yml)在原生 AMD64 和 ARM64 环境内编译带补丁的 Qt、WebKit、libwkhtmltox 和两个命令行工具。测试产物保留七天，不会发布正式版本或推送镜像。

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

A final table row that fits exactly no longer reserves space for another row. For normal horizontal documents, the print layout also checks whether only the bottom body margin extends onto the last sheet. The regression suite covers positioned text, forced breaks and painted blocks without text.

表格末行恰好排满页面时，不再为下一行预留空间。普通横排文档还会检查是否只有正文下边距延伸到最后一页。回归测试涵盖定位文字、强制分页和无文字的色块。

When comparing archived reports, restore the original images, fonts, page size and orientation first. Compare text and image counts on each page before tuning `--zoom` for an individual template. Equal page totals alone can hide a shifted row.

复核历史报表时，先恢复图片、字体、纸型和方向，再逐页比较文字与图片数量。必要时单独调整模板的 `--zoom` 参数。总页数相同仍可能有表格行跨页错位。

The [Linux C API test](pdf_lifetime.c) reuses one process for 56 conversions. It measures resident memory growth after eight warm-up runs against the total size of the remaining PDFs. Keep calling `wkhtmltopdf_destroy_converter` after consuming each result. When the library creates its own Qt application, it now processes deferred deletions before creating the next PDF converter.

[Linux C 接口测试](pdf_lifetime.c)在同一进程中转换 56 次，预热 8 次后比较常驻内存增量与后续 PDF 的总体积。每次读取结果后仍需调用 `wkhtmltopdf_destroy_converter`。由库创建 Qt 应用时，会在创建下一个 PDF 转换器前处理延迟释放的对象。

## Test packages · 测试包

After each successful installation test, download `<format>-<target>-<arch>` (e.g. `deb-noble-arm64` or `rpm-el10-amd64`) for the package and its SHA-256 checksum. The separate `source-<target>-<arch>` artifact contains a tarball of the compiled installation tree. Use a fresh container because the development package shares the name `wkhtmltox` with the compatibility build and can replace it.

安装测试通过后，下载对应的 `<格式>-<目标>-<架构>` 产物（如 `deb-noble-arm64`、`rpm-el10-amd64`）即可获得安装包和 SHA-256 校验文件。`source-<目标>-<架构>` 另含编译后的安装目录压缩包。开发包与兼容版同名，安装可能替换现有的 `wkhtmltox`，请在全新容器中测试。

The final Docker command checks the checksum, installs the package without recommended extras, renders PDF and PNG, then installs test tools, runs the regression suite and C consumer, and purges the package.

最后一条 Docker 命令先校验文件，仅安装必要依赖并生成 PDF 和 PNG，再安装测试工具、运行回归测试和 C 接口示例，最后卸载并检查文件清理情况。

## Windows x64

The [Windows workflow](../../.github/workflows/windows-source.yml) cross-compiles OpenSSL, Qt, WebKit, both tools and the DLL with MinGW-w64 in Debian 12. A Windows Server 2025 job unpacks the portable ZIP, checks the PE architecture and C exports, exercises both media settings, and renders a two-document PDF, a table with a forced page break and trailing rowspan, and a PNG. Download `source-windows-x64` for the tested ZIP and SHA-256 file. The intermediate `windows-cross` artifact is unverified. This job does not publish a release.

[Windows 流水线](../../.github/workflows/windows-source.yml)在 Debian 12 上利用 MinGW-w64 交叉编译 OpenSSL、Qt、WebKit、两个命令行工具和 DLL。Windows Server 2025 运行器解压便携包，检查 x64 架构及 C 导出符号，验证两个媒体错误设置、多文档 PDF、跨行分页和 PNG。请下载验证后的 `source-windows-x64`（ZIP 和 SHA-256），`windows-cross` 是测试前的中间产物。此任务不发布正式版本。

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
