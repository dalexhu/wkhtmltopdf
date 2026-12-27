# wkhtmltopdf and wkhtmltoimage

**English** · [简体中文](README.zh-CN.md) · [Open an issue](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) · [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)

**Development branch.** [Build 0.12.6.2 from source](packaging/source/README.md) on Debian 13, Ubuntu 24.04/26.04 or AlmaLinux 9/10 (AMD64 and ARM64). The downloads and Docker examples below refer to the stable compatibility release.

[![Release](https://img.shields.io/github/v/release/dalexhu/wkhtmltopdf)](https://github.com/dalexhu/wkhtmltopdf/releases/latest)
[![Docker pulls](https://img.shields.io/docker/pulls/dalexhu/wkhtmltopdf)](https://hub.docker.com/r/dalexhu/wkhtmltopdf)
[![Packages](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml)
[![Docker Hub](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml)

The [upstream wkhtmltopdf repository](https://github.com/wkhtmltopdf/wkhtmltopdf) was archived on January 2, 2023, and is now read-only.

The stable branch of this independent community fork repackages and tests the original patched Qt binaries for Linux (x86-64 and ARM64) and Windows (x64). `wkhtmltopdf` converts HTML to PDF and `wkhtmltoimage` converts HTML to images. Both run without a graphical desktop. The rendering engine remains unchanged.

The `packaging-0.12.6` branch is based on upstream [0.12.6.x](https://github.com/wkhtmltopdf/wkhtmltopdf/tree/0.12.6.x). GitHub compares it with upstream `master` (`0.12.7-dev`) by default. The displayed commit gap does not measure missing stable updates.

## Downloads

[Download compatibility release 5](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6-compat.5) for installation commands, checksums and source code. [View test results](https://github.com/dalexhu/wkhtmltopdf/actions/runs/50655602032).

| System | Package | Tool version |
| --- | --- | --- |
| Debian 13 | trixie DEB | 0.12.6.1 |
| Ubuntu 24.04 / 26.04 | noble / resolute DEB | 0.12.6.1 |
| AlmaLinux 9 / 10 | el9 / el10 RPM | 0.12.6.1 |
| Windows 11 | portable x64 ZIP | 0.12.6 |

Choose `arm64.deb` or `aarch64.rpm` for ARM64 Linux, and `amd64.deb` or `x86_64.rpm` for Intel/AMD Linux. Check the host with `uname -m`. Windows on ARM uses x64 emulation. There is no native Windows ARM64 build.

**Only render trusted HTML and resources.** This packaging update retains the old WebKit engine and does not include security fixes. Read the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Docker

[Docker Hub](https://hub.docker.com/r/dalexhu/wkhtmltopdf) provides Debian 13 slim images for Linux AMD64 and ARM64. Use `0.12.6-compat.5-r3` for the standard image or `0.12.6-compat.5-r3-cjk` for Noto CJK fonts. The moving tags are `latest` and `latest-cjk`.

Since `r2`, both images include Noto Emoji, so ✅, ⚠ and 🔥 print as black outlines. Color emoji are not supported, and emoji made of several characters, such as flags, are not joined.

Convert a self-contained HTML file without mounting the host directory. The container runs as UID 10001. The host shell writes the output file.

```sh
docker run --rm -i --network none --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3-cjk -q - - < report.html > report.pdf

docker run --rm -i --network none --read-only --tmpfs /tmp \
  --entrypoint wkhtmltoimage dalexhu/wkhtmltopdf:0.12.6-compat.5-r3 \
  -q --format png - - < report.html > report.png
```

### Loading images and CSS

The examples above disable networking. Missing resources can still produce a successful exit code. Remove `-q` to see warnings and inspect the output.

**Online resources.** Allow network access only for trusted pages and resources. This example assumes an existing `reports-net` network with a reachable report service. Pass the page URL directly so relative paths resolve against it.

```sh
docker run --rm --network reports-net --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6-compat.5-r3-cjk \
  http://reports:8000/report.html - > report.pdf
```

For HTML on stdin, use absolute URLs or put `<base href="http://reports:8000/">` before resource references in `<head>`. Inside the container, `localhost` refers to the container itself.

**Offline resources.** Place the HTML, images and CSS in a dedicated `report-assets/` directory, preserving relative paths. Mount it read-only and allow local resources only under `/data`.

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

### Verify signatures and build attestations

Starting with `r3`, each variant has a keyless Cosign signature on its multi-platform OCI index. The index includes an SPDX software bill of materials (SBOM) and SLSA build provenance for each platform. This signature covers the image index only. Standalone packages and earlier revisions are outside its scope.

From the repository root, run the following with Cosign 3, Docker Buildx and jq. The script verifies the signature by digest, checks both platforms for attestations and prints a digest-pinned image reference for deployment.

```sh
./docker/verify.sh 0.12.6-compat.5-r3 refs/heads/packaging-0.12.6
./docker/verify.sh 0.12.6-compat.5-r3-cjk refs/heads/packaging-0.12.6
```

These images were published by a [manual workflow run](https://github.com/dalexhu/wkhtmltopdf/actions/runs/52006381541) on the default branch. For a build triggered by a GitHub Release, pass the expected `refs/tags/<release-tag>` instead. Provenance describes image assembly. Qt and WebKit remain upstream prebuilt binaries.

## Rebuild the packages

The scripts verify and repackage pinned binaries from [upstream packaging](https://github.com/wkhtmltopdf/packaging). To build and test the Debian package, run the following from this repository on an x86-64 or ARM64 Docker host.

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

See the [workflow](.github/workflows/packages.yml) for other Linux targets. On Windows run `.\packaging\windows.ps1` in PowerShell. Outputs go into `dist/`. For engine builds use the matching Qt and packaging sources in the release source bundle.

## Maintenance and roadmap

We maintain package dependencies, Docker images, fonts and compatibility tests. Package, image and tool versions differ. For example, `r3` in `0.12.6-compat.5-r3` identifies an image revision. The Linux tools still report `0.12.6.1`.

Next we plan to expand pagination and multilingual font tests and evaluate signing standalone packages. These plans have no target release date.
