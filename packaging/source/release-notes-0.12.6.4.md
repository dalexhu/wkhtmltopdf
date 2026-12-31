wkhtmltopdf 0.12.6.4 with patched Qt, compiled from source for Linux (x86-64 and ARM64) and Windows (x64). It fixes one pagination bug in 0.12.6.3.

**Only use trusted HTML and resources.** This release keeps the old WebKit engine, contains no security fixes for it and ignores TLS certificate errors. See the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Fix

- Tables: rows that contain nested tables no longer keep blank space from an earlier layout position. A nested table that crossed a page while the layout was still being worked out made its row too tall, and the row kept that height after it moved. This left large gaps and placed vertically centered cells, such as a name or date, lower than the signature beside them.

**Page breaks can change.** Documents with nested tables can become shorter, and images can move to earlier pages. Compare your own reports before you upgrade.

If you upgrade from compatibility release 5 or older, read the [0.12.6.2 upgrade notes](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6.2) first. They cover the new install path, page count changes and C API shutdown.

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
sudo apt install ./wkhtmltox_0.12.6.4-1.trixie_amd64.deb   # Debian and Ubuntu
sudo dnf install ./wkhtmltox-0.12.6.4-1.el9.x86_64.rpm     # AlmaLinux
```

On Windows extract the ZIP and run `.\wkhtmltox\bin\wkhtmltopdf.exe --version`. Install CJK fonts separately if you need them.

Docker images are `dalexhu/wkhtmltopdf:0.12.6.4-r1` and `dalexhu/wkhtmltopdf:0.12.6.4-r1-cjk`.

`wkhtmltox-0.12.6.4-sources.tar.gz` contains the application and Qt sources. Apply `packaging/source/qt.rendering.patch` to `qt/` before building. GitHub's automatic source archives omit Qt.

## 中文说明

本版本从源码编译，修复 0.12.6.3 的一个分页问题。**仅用于可信的 HTML 和资源**：仍使用旧版 WebKit，不含针对它的安全修复，并会忽略 TLS 证书错误。

- **修复嵌套表格留下的空白和错位。** 排版过程中，内层表格如果暂时跨页，所在行会被撑高，移到最终位置后高度却没有恢复。结果是页面出现大片空白，垂直居中的姓名、日期也会比旁边的签名低。现在会按最终位置重新计算行高。
- **分页位置会变化。** 含嵌套表格的文档页数可能减少，图片可能提前到前面的页面，升级前请先用自己的报表对比。
- **从兼容版本 5 或更早版本升级时**，请先阅读 [0.12.6.2 的升级说明](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6.2)，其中说明了安装路径、页数和 C 接口关闭行为的变化。
