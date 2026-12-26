# wkhtmltopdf 和 wkhtmltoimage

[English](README.md) · **简体中文** · [反馈问题](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [安全政策](SECURITY.md)

[![Release](https://img.shields.io/github/v/release/dalexhu/wkhtmltopdf)](https://github.com/dalexhu/wkhtmltopdf/releases/latest)
[![Docker pulls](https://img.shields.io/docker/pulls/dalexhu/wkhtmltopdf)](https://hub.docker.com/r/dalexhu/wkhtmltopdf)
[![Packages](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml)
[![Docker Hub](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml)

[wkhtmltopdf 上游仓库](https://github.com/wkhtmltopdf/wkhtmltopdf)已于 2023 年 1 月 2 日归档，现为只读状态。

本项目是由社区独立维护的分支。我们使用上游提供的二进制文件（含打过补丁的 Qt），为 Linux（x86-64 和 ARM64）及 Windows（x64）重新打包并测试。`wkhtmltopdf` 将 HTML 转为 PDF，`wkhtmltoimage` 将 HTML 转为图片。两者均可在无图形桌面的环境中运行。本分支保留了原有的渲染引擎。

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

[Docker Hub](https://hub.docker.com/r/dalexhu/wkhtmltopdf) 提供基于 Debian 13 slim 的 Linux AMD64 和 ARM64 镜像。标准版标签为 `0.12.6-compat.5-r2`，含 Noto 中日韩字体的版本为 `0.12.6-compat.5-r2-cjk`。两个版本也可分别使用跟随更新的 `latest` 和 `latest-cjk` 标签。

从 `r2` 起，两个版本都带 Noto Emoji 字体，✅、⚠、🔥 会显示为黑色轮廓。不支持彩色 Emoji；国旗这类由几个字符组成的 Emoji 不会拼合。

以下示例适用于资源已内嵌的 HTML 文件，无需挂载宿主机目录。容器以 UID 10001 运行，输出文件由宿主机的 Shell 写入。

```sh
docker run --rm -i --network none --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r2-cjk -q - - < report.html > report.pdf

docker run --rm -i --network none --read-only --tmpfs /tmp \
  --entrypoint wkhtmltoimage dalexhu/wkhtmltopdf:0.12.6-compat.5-r2 \
  -q --format png - - < report.html > report.png
```

## 重新打包

打包脚本从[上游打包仓库](https://github.com/wkhtmltopdf/packaging)下载指定版本的二进制文件，校验后重新打包。在装有 Docker 的 x86-64 或 ARM64 主机上，进入仓库根目录，运行以下命令即可构建并测试 Debian 13 安装包。

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

其他 Linux 发行版的镜像和参数见[构建工作流](.github/workflows/packages.yml)。在 Windows 上，请在 PowerShell 中运行 `.\packaging\windows.ps1`。安装包生成在 `dist/` 目录下。如需从源码编译渲染引擎，请使用发布页源码包中与工具版本匹配的 Qt 源码和打包脚本。

## 维护范围与路线图

目前维护安装包依赖、Docker 镜像、字体和兼容性测试。安装包、镜像与工具本身分别使用不同的版本号。例如，`0.12.6-compat.5-r2` 中的 `r2` 仅表示镜像修订，Linux 工具仍报告 `0.12.6.1`。

下一步计划扩充分页和多语言字体回归测试，评估多架构镜像签名、软件物料清单（SBOM）和构建来源证明。长期目标是验证能否从源码构建带补丁的 Qt 和这两个工具。这些工作尚未确定发布日期。
