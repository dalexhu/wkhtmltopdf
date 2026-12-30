wkhtmltopdf 0.12.6.3 with patched Qt, compiled from source for Linux (x86-64 and ARM64) and Windows (x64). It fixes one pagination bug in 0.12.6.2.

**Only use trusted HTML and resources.** This release keeps the old WebKit engine, contains no security fixes for it and ignores TLS certificate errors. See the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Fix

- Tables: a row no longer splits across two pages when an image or SVG is taller than its fixed-height box. A drawn signature could move to the next page while the name and date beside it stayed behind. The whole row now moves together.

Rows that were split before can now start on the next page. Compare your own reports before you upgrade.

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
sudo apt install ./wkhtmltox_0.12.6.3-1.trixie_amd64.deb   # Debian and Ubuntu
sudo dnf install ./wkhtmltox-0.12.6.3-1.el9.x86_64.rpm     # AlmaLinux
```

On Windows extract the ZIP and run `.\wkhtmltox\bin\wkhtmltopdf.exe --version`. Install CJK fonts separately if you need them.

Docker images are `dalexhu/wkhtmltopdf:0.12.6.3-r1` and `dalexhu/wkhtmltopdf:0.12.6.3-r1-cjk`.

`wkhtmltox-0.12.6.3-sources.tar.gz` contains the application and Qt sources. Apply `packaging/source/qt.rendering.patch` to `qt/` before building. GitHub's automatic source archives omit Qt.

## 中文说明

本版本从源码编译，修复 0.12.6.2 的一个分页问题。**仅用于可信的 HTML 和资源**：仍使用旧版 WebKit，不含针对它的安全修复，并会忽略 TLS 证书错误。

- **修复表格行被拆到两页。** 图片或 SVG 高于所在的固定高度容器时，以前可能只有图片移到下一页，例如手写签名与同一行的姓名、日期分开。现在整行一起移动。
- **分页位置可能变化。** 以前被拆开的行现在可能从下一页开始，升级前请先用自己的报表对比。
- **从兼容版本 5 或更早版本升级时**，请先阅读 [0.12.6.2 的升级说明](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6.2)，其中说明了安装路径、页数和 C 接口关闭行为的变化。
