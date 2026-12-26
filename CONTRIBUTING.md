# Contributing / 贡献指南

We welcome issues and pull requests in English or Chinese. This fork maintains packaging and compatibility tests for the original patched Qt binaries. For security concerns, follow [SECURITY.md](SECURITY.md).

## Reporting a problem

[Open an issue](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) with the package filename or image digest, OS, CPU architecture, command and expected output. The tool’s version alone does not identify a packaging revision. For font problems include a minimal HTML sample and the font family. Use synthetic data.

## Proposing a change

1. Branch from `packaging-0.12.6` and target that branch in your pull request. Discuss new platforms or engine changes in an issue first.
2. Keep changes focused. For new binary inputs, document the upstream URL, checksum, license and matching source. For rendering fixes, include a minimal regression test.
3. Run the relevant checks below and list the tested platforms. Identify anything you could not test. Keep [English](README.md) and [Chinese](README.zh-CN.md) instructions in sync.
4. Do not push images or publish releases as part of a contribution. No Docker Hub write token is needed for local tests.

## 中文说明

欢迎用中文或英文提交 Issue 和 PR。本项目维护上游 patched Qt 二进制文件的打包和兼容性测试。安全问题请按[安全政策](SECURITY.md)私密报告。

[反馈问题](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose)时请注明安装包文件名或镜像摘要、系统、架构、运行命令和预期结果。仅凭工具版本无法区分打包修订版。字体问题请提供最小 HTML 示例及字体名称，使用模拟数据。

1. 从 `packaging-0.12.6` 创建分支，向该分支提交 PR。新增平台或修改引擎前请先开 Issue 讨论。
2. 每个 PR 聚焦一个问题。引入二进制文件时请注明上游地址、校验值、许可证和对应源码。渲染修复请附最小回归测试。
3. 运行相关检查，在 PR 中列出已测平台和未验证项。同步更新中英文 README。
4. 贡献代码无需发布镜像或版本，本地测试也无需 Docker Hub 写权限。

## Local checks / 本地验证

Run from the repository root. Linux packaging tests install dependencies in a disposable container. See [the platform matrix](.github/workflows/packages.yml) for other targets. On Windows run `.\packaging\windows.ps1` in PowerShell.

请从仓库根目录执行。Linux 打包测试在临时容器中安装依赖，其他平台见[构建矩阵](.github/workflows/packages.yml)。Windows 请在 PowerShell 中运行 `.\packaging\windows.ps1`。

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

For Docker changes, use Bash with Docker Buildx, curl, shasum, file and Poppler tools. Use the package release number without the image revision. Set `arch=arm64` on ARM64.

修改 Docker 镜像时，请在 Bash 中使用 Docker Buildx、curl、shasum、file 和 Poppler 工具。版本号使用安装包版本，不带镜像修订后缀。ARM64 主机请设置 `arch=arm64`。

```bash
set -e
version=0.12.6-compat.5
arch=amd64
docker/build.sh "$version" "$arch"
for variant in standard cjk; do
  docker/test.sh "$arch" "wkhtmltopdf-local:$version-$arch-$variant" "$variant"
done
```
