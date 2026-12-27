# wkhtmltopdf 和 wkhtmltoimage

[English](README.md) · **简体中文** · [反馈问题](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md)

**当前为开发分支。** 可在 Debian 13、Ubuntu 24.04/26.04 或 AlmaLinux 9/10（AMD64 和 ARM64）上[从源码构建 0.12.6.2](packaging/source/README.md)。下方下载链接和 Docker 示例仍对应已发布的兼容版。

[![Release](https://img.shields.io/github/v/release/dalexhu/wkhtmltopdf)](https://github.com/dalexhu/wkhtmltopdf/releases/latest)
[![Docker pulls](https://img.shields.io/docker/pulls/dalexhu/wkhtmltopdf)](https://hub.docker.com/r/dalexhu/wkhtmltopdf)
[![Packages](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml)
[![Docker Hub](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml)

[wkhtmltopdf 上游仓库](https://github.com/wkhtmltopdf/wkhtmltopdf)已于 2023 年 1 月 2 日归档，现为只读状态。

本项目由社区独立维护。稳定分支使用上游提供的二进制文件（含打过补丁的 Qt），为 Linux（x86-64 和 ARM64）及 Windows（x64）重新打包并测试。`wkhtmltopdf` 将 HTML 转为 PDF，`wkhtmltoimage` 将 HTML 转为图片。两者均可在无图形桌面的环境中运行。稳定版保留了原有的渲染引擎。

本仓库的 `packaging-0.12.6` 分支基于上游 [0.12.6.x](https://github.com/wkhtmltopdf/wkhtmltopdf/tree/0.12.6.x) 稳定分支。GitHub 默认将它与上游 `master`（`0.12.7-dev`）比较，因此页面上的落后提交数不代表缺少稳定版更新。

## 下载

[兼容版本 v0.12.6-compat.5 发布页](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6-compat.5)提供安装包、安装命令、校验值和源码。[查看测试结果](https://github.com/dalexhu/wkhtmltopdf/actions/runs/50655602032)。

| 操作系统 | 安装包 | 工具版本 |
| --- | --- | --- |
| Debian 13 | trixie DEB | 0.12.6.1 |
| Ubuntu 24.04 / 26.04 | noble / resolute DEB | 0.12.6.1 |
| AlmaLinux 9 / 10 | el9 / el10 RPM | 0.12.6.1 |
| Windows 11 | x64 便携版 ZIP | 0.12.6 |

在 Linux 上运行 `uname -m` 查看处理器架构。ARM64（aarch64）请选择文件名以 `arm64.deb` 或 `aarch64.rpm` 结尾的安装包，Intel/AMD（x86-64）请选择 `amd64.deb` 或 `x86_64.rpm`。Windows ARM64 设备通过 x64 模拟运行，目前没有原生 Windows ARM64 版本。

**仅渲染可信的 HTML 及其引用的资源。** 本次打包沿用旧版 WebKit 引擎，未包含安全修复。请阅读[上游安全提示](https://wkhtmltopdf.org/downloads.html)。

## Docker

[Docker Hub](https://hub.docker.com/r/dalexhu/wkhtmltopdf) 提供基于 Debian 13 slim 的 Linux AMD64 和 ARM64 镜像。标准版标签为 `0.12.6-compat.5-r3`，含 Noto 中日韩字体的版本为 `0.12.6-compat.5-r3-cjk`。两个版本也可分别使用跟随更新的 `latest` 和 `latest-cjk` 标签。

从 `r2` 起，两个版本都带 Noto Emoji 字体，✅、⚠、🔥 会显示为黑色轮廓。不支持彩色 Emoji；国旗这类由几个字符组成的 Emoji 不会拼合。

以下示例适用于资源已内嵌的 HTML 文件，无需挂载宿主机目录。容器以 UID 10001 运行，输出文件由宿主机的 Shell 写入。

```sh
docker run --rm -i --network none --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3-cjk -q - - < report.html > report.pdf

docker run --rm -i --network none --read-only --tmpfs /tmp \
  --entrypoint wkhtmltoimage dalexhu/wkhtmltopdf:0.12.6-compat.5-r3 \
  -q --format png - - < report.html > report.png
```

### 加载图片和 CSS

上面的命令禁用了网络。缺少图片或样式时，工具仍可能返回成功。排查问题时去掉 `-q` 查看警告，并检查实际输出。

**在线资源**。仅对可信页面和资源开放网络。下例假设容器可通过已有的 `reports-net` 网络访问报表服务。直接传入页面 URL，相对路径会基于该 URL 解析。

```sh
docker run --rm --network reports-net --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3-cjk \
  http://reports:8000/report.html - > report.pdf
```

用标准输入传入 HTML 时，请使用绝对 URL，或在 `<head>` 中的其他资源引用前加上 `<base href="http://reports:8000/">`。容器中的 `localhost` 指向容器自身。

**离线资源**。把 HTML、图片和 CSS 按相对路径放在单独的 `report-assets/` 目录中。以下命令只读挂载该目录，并将本地资源访问限制在 `/data`。

```sh
docker run --rm --network none --read-only --tmpfs /tmp \
  -v "$PWD/report-assets:/data:ro" \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3-cjk \
  --allow /data /data/report.html - > report.pdf

docker run --rm --network none --read-only --tmpfs /tmp \
  -v "$PWD/report-assets:/data:ro" --entrypoint wkhtmltoimage \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3 \
  --allow /data --format png /data/report.html - > report.png
```

### 验证镜像签名和构建证明

从 `r3` 开始，标准版和 CJK 版分别使用 Cosign 无密钥签名。签名覆盖多架构 OCI 索引，其中每个架构均附带 SPDX 软件物料清单（SBOM）和 SLSA 构建来源证明。签名范围限于镜像索引，不包含独立安装包和旧标签。

在仓库根目录使用 Cosign 3、Docker Buildx 和 jq 运行以下命令。脚本按摘要验签，检查两个架构的证明，并输出可用于部署的镜像引用。

```sh
./docker/verify.sh 0.12.6-compat.5-r3 refs/heads/packaging-0.12.6
./docker/verify.sh 0.12.6-compat.5-r3-cjk refs/heads/packaging-0.12.6
```

上述版本由默认分支[手动触发的工作流](https://github.com/dalexhu/wkhtmltopdf/actions/runs/52006381541)发布。对于由 GitHub Release 触发的版本，请将第二个参数改为预期的 `refs/tags/<发布标签>`。证明描述镜像打包过程。Qt 和 WebKit 仍使用上游预编译文件。

## 重新打包

打包脚本从[上游打包仓库](https://github.com/wkhtmltopdf/packaging)下载指定版本的二进制文件，校验后重新打包。在装有 Docker 的 x86-64 或 ARM64 主机上，进入仓库根目录，运行以下命令即可构建并测试 Debian 13 安装包。

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

其他 Linux 发行版的镜像和参数见[构建工作流](.github/workflows/packages.yml)。在 Windows 上，请在 PowerShell 中运行 `.\packaging\windows.ps1`。安装包生成在 `dist/` 目录下。如需从源码编译渲染引擎，请使用发布页源码包中与工具版本匹配的 Qt 源码和打包脚本。

## 维护范围与路线图

目前维护安装包依赖、Docker 镜像、字体和兼容性测试。安装包、镜像与工具本身分别使用不同的版本号。例如，`0.12.6-compat.5-r3` 中的 `r3` 仅表示镜像修订，Linux 工具仍报告 `0.12.6.1`。

下一步计划扩充分页和多语言字体回归测试，并评估独立安装包签名。这些工作尚未确定发布日期。
