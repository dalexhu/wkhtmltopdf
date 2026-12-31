# Contributing / 贡献指南

We welcome issues and pull requests in English or Chinese. This fork maintains source builds, packages and compatibility tests of wkhtmltopdf with patched Qt. For security concerns, follow [SECURITY.md](SECURITY.md).

## Reporting a problem

[Open an issue](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) with the package filename or image digest, OS, CPU architecture, command and expected output. The tool’s version alone does not identify a packaging revision. For font problems include a minimal HTML sample and the font family. Use synthetic data.

## Proposing a change

1. Branch from `source-0.12.6.2` and target that branch in your pull request. Discuss new platforms or engine changes in an issue first.
2. Keep changes focused. For new binary inputs, document the upstream URL, checksum, license and matching source. For rendering fixes, include a minimal regression test.
3. Run the relevant checks below and list the tested platforms. Identify anything you could not test. Keep [English](README.md) and [Chinese](README.zh-CN.md) instructions in sync.
4. Do not push images or publish releases as part of a contribution. No Docker Hub write token is needed for local tests.

## 中文说明

欢迎用中文或英文提交 Issue 和 PR。本项目维护含 patched Qt 的 wkhtmltopdf 源码构建、安装包和兼容性测试。安全问题请按[安全政策](SECURITY.md)私密报告。

[反馈问题](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose)时请注明安装包文件名或镜像摘要、系统、架构、运行命令和预期结果。仅凭工具版本无法区分打包修订版。字体问题请提供最小 HTML 示例及字体名称，使用模拟数据。

1. 从 `source-0.12.6.2` 创建分支，向该分支提交 PR。新增平台或修改引擎前请先开 Issue 讨论。
2. 每个 PR 聚焦一个问题。引入二进制文件时请注明上游地址、校验值、许可证和对应源码。渲染修复请附最小回归测试。
3. 运行相关检查，在 PR 中列出已测平台和未验证项。同步更新中英文 README。
4. 贡献代码无需发布镜像或版本，本地测试也无需 Docker Hub 写权限。

## Local checks / 本地验证

Run from the repository root. For engine changes follow [the source build guide](packaging/source/README.md). The command below tests the older compatibility package in a disposable container.

请从仓库根目录执行。修改引擎时请按[源码构建说明](packaging/source/README.md)验证。以下命令在临时容器中测试旧的兼容版安装包。

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

For Docker changes, use Bash with Docker Buildx, curl, shasum, file and Poppler tools. Use the package version without the image revision. To test a package before its release, copy it to `docker/packages/` and set `LOCAL_PACKAGE=1` for `docker/build.sh`. Set `arch=arm64` on ARM64.

修改 Docker 镜像时，请在 Bash 中使用 Docker Buildx、curl、shasum、file 和 Poppler 工具。版本号使用安装包版本，不带镜像修订后缀。测试尚未发布的安装包时，先把它复制到 `docker/packages/`，再为 `docker/build.sh` 设置 `LOCAL_PACKAGE=1`。ARM64 主机请设置 `arch=arm64`。

```bash
set -e
version=0.12.6.4
arch=amd64
docker/build.sh "$version" "$arch"
for variant in standard cjk; do
  docker/test.sh "$arch" "wkhtmltopdf-local:$version-$arch-$variant" "$variant"
done
```
