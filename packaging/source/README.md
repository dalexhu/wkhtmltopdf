# Debian 13 source builds · Debian 13 源码构建

**0.12.6.2 is a development build.** The [source workflow](../../.github/workflows/source.yml) builds patched Qt, WebKit, libwkhtmltox and both tools on native AMD64 and ARM64 runners. It retains test archives for seven days. It never publishes releases or Docker images.

**0.12.6.2 仍在开发中。** [源码流水线](../../.github/workflows/source.yml)在原生 AMD64 和 ARM64 环境内编译带补丁的 Qt、WebKit、libwkhtmltox 和两个命令行工具。测试产物保留七天，不会发布正式版本或推送镜像。

## Build locally · 本机构建

Run from a fresh clone on either architecture with Git and Docker installed. The build uses a disposable container and a fresh build directory. Allow network access for source and package downloads. Regression fixtures use temporary files and a loopback HTTP server.

在安装了 Git 和 Docker 的主机上执行以下命令。容器退出后自动清理，构建产物保存在新建的临时目录中。下载源码和安装依赖需要联网，回归测试只使用临时文件和本地回环 HTTP 服务。

```sh
git clone --branch source-0.12.6.2 --recurse-submodules https://github.com/dalexhu/wkhtmltopdf.git
cd wkhtmltopdf
out=$(mktemp -d)
docker run --rm -v "$PWD:/src:ro" -v "$PWD/qt:/src/qt" -v "$out:/build" \
  -w /src -e JOBS=4 debian:13 bash -ec '
    bash packaging/source/deps.sh
    bash packaging/source/qt.sh
    bash packaging/source/app.sh
    bash packaging/source/check.sh
    bash packaging/source/deb.sh
  '
ls "$out/dist/usr/local/bin"
docker run --rm -v "$PWD:/src:ro" -v "$out:/build:ro" -w /src \
  debian:13 bash packaging/source/test-deb.sh
```

The gitlink pins [dalexhu/qt](https://github.com/dalexhu/qt/tree/wk-0.12.6.2). CI downloads that commit as a tarball and verifies [its checksum](qt.sha256). When changing Qt, update both pins and start with an empty build directory. GCC 12 is selected for the legacy sources.

Qt 版本由 Git 子模块提交锁定。CI 下载该提交对应的源码包并校验 SHA-256。升级 Qt 时需同步更新子模块和校验值，并用空目录重建。旧版源码使用 GCC 12。

## Debian test packages · Debian 测试包

The workflow uploads `deb-trixie-amd64` and `deb-trixie-arm64` after testing each package. Each artifact contains a DEB and its SHA-256 checksum. The DEB installs under `/usr`. It shares the `wkhtmltox` package name with the compatibility build and will replace it on upgrade. Use a fresh container for testing.

流水线分别验证两个架构的安装包，通过后上传 `deb-trixie-amd64` 和 `deb-trixie-arm64`，内含 DEB 和 SHA-256 校验文件。开发包安装到 `/usr`，与兼容版同名，升级会替换已安装的 `wkhtmltox`。请在全新容器中测试。

The final Docker command checks the checksum, installs the package without recommended extras, renders PDF and PNG, then installs test tools, runs the regression suite and C consumer, and purges the package.

最后一条 Docker 命令先校验文件，仅安装必要依赖并生成 PDF 和 PNG，再安装测试工具、运行回归测试和 C 接口示例，最后卸载并检查文件清理情况。

## Backports · 移植记录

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
