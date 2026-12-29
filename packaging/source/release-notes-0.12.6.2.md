wkhtmltopdf 0.12.6.2 with patched Qt, compiled from source for Linux (x86-64 and ARM64) and Windows (x64). It replaces compatibility release 5, which repackaged the upstream binaries.

**Only use trusted HTML and resources.** This release keeps the old WebKit engine, contains no security fixes for it and ignores TLS certificate errors. See the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Before you upgrade

- **Page counts can change.** Some reports lose an empty last page, and nested tables keep rows that were missing before. Compare your own reports first.
- **Linux packages install into `/usr`.** Compatibility releases used `/usr/local`. Change scripts that call `/usr/local/bin/wkhtmltopdf` and programs that load `/usr/local/lib/libwkhtmltox.so`. The Docker images keep links for the old tool paths.
- **C API shutdown.** The library keeps its Qt application until the process exits. You can call `wkhtmltopdf_init` again after `wkhtmltopdf_deinit`, but only on the same thread. Other threads get 0. A host program cannot create its own `QApplication` after using the library.

## Fixes

- Tables: no trailing blank page when the last row ends exactly at the page boundary, no lost rows in nested tables, and page breaks set on table rows now work.
- Windows: Unicode paths and option values on the command line. Arguments read with `--read-args-from-stdin` still use the active code page.
- Links and text: encoded and Unicode link destinations, and correct CJK characters when text is copied from a PDF.
- C API: memory is released between conversions and at shutdown, output stays correct after a new init, `load.mediaLoadErrorHandling` can be set, and debug and info callbacks are available.
- Loading: `abort`, `skip` and `ignore` now also apply to denied and failed requests.
- Fixed a crash in JavaScript property enumeration and reads of uninitialized memory on Linux without a display.

## Downloads

Run `uname -m` on Linux. Choose ARM64 for `aarch64` and AMD64 for `x86_64`.

| System | ARM64 | AMD64 |
| --- | --- | --- |
| Debian 13 | `trixie_arm64.deb` | `trixie_amd64.deb` |
| Ubuntu 24.04 | `noble_arm64.deb` | `noble_amd64.deb` |
| Ubuntu 26.04 | `resolute_arm64.deb` | `resolute_amd64.deb` |
| AlmaLinux 9 | `el9.aarch64.rpm` | `el9.x86_64.rpm` |
| AlmaLinux 10 | `el10.aarch64.rpm` | `el10.x86_64.rpm` |
| Windows | | `windows-x64.zip` |

Download the package and `SHA256SUMS` into an empty directory. The packages are unsigned.

```sh
sha256sum --ignore-missing -c SHA256SUMS
sudo apt install ./wkhtmltox_0.12.6.2-1.trixie_amd64.deb   # Debian and Ubuntu
sudo dnf install ./wkhtmltox-0.12.6.2-1.el9.x86_64.rpm     # AlmaLinux
```

On Windows extract the ZIP and run `.\wkhtmltox\bin\wkhtmltopdf.exe --version`. Install CJK fonts separately if you need them.

Docker images are `dalexhu/wkhtmltopdf:0.12.6.2-r1` and `dalexhu/wkhtmltopdf:0.12.6.2-r1-cjk`.

`wkhtmltox-0.12.6.2-sources.tar.gz` contains the application and Qt sources. Apply `packaging/source/qt.rendering.patch` to `qt/` before building. GitHub's automatic source archives omit Qt.

## 中文说明

本版本从源码编译，取代重新打包上游二进制文件的兼容版本 5。**仅用于可信的 HTML 和资源**：仍使用旧版 WebKit，不含针对它的安全修复，并会忽略 TLS 证书错误。

升级前请注意：

- **页数可能变化。** 部分报表末尾的空白页会消失，嵌套表格中以前丢失的行会恢复。请先用自己的报表对比。
- **Linux 安装路径改为 `/usr`。** 兼容版使用 `/usr/local`，写死路径的脚本和加载动态库的程序需要修改。Docker 镜像保留了旧的命令路径。
- **C 接口关闭后，Qt 应用会保留到进程退出。** 可以再次初始化，但必须在同一线程，其他线程会返回 0。使用过本库的程序不能再创建自己的 `QApplication`。

主要修复：表格末行排满时多出空白页、嵌套表格丢行、表格行强制分页无效、Windows 命令行的 Unicode 路径和参数、含编码或中文的链接目标、从 PDF 复制中文得到错误字符，以及 C 接口反复转换时的内存增长。
