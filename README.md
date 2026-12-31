# wkhtmltopdf and wkhtmltoimage

**English** · [简体中文](README.zh-CN.md) · [Open an issue](https://github.com/dalexhu/wkhtmltopdf/issues/new/choose) · [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)

[![Release](https://img.shields.io/github/v/release/dalexhu/wkhtmltopdf)](https://github.com/dalexhu/wkhtmltopdf/releases/latest)
[![Docker pulls](https://img.shields.io/docker/pulls/dalexhu/wkhtmltopdf)](https://hub.docker.com/r/dalexhu/wkhtmltopdf)
[![Linux](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/source.yml/badge.svg?branch=source-0.12.6.2)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/source.yml)
[![Windows](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/windows-source.yml/badge.svg?branch=source-0.12.6.2)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/windows-source.yml)
[![Docker Hub](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml/badge.svg)](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/docker.yml)

The [upstream wkhtmltopdf repository](https://github.com/wkhtmltopdf/wkhtmltopdf) was archived on January 2, 2023, and is now read-only.

This independent community fork compiles wkhtmltopdf 0.12.6.4 and its patched Qt from source for Linux (x86-64 and ARM64) and Windows (x64). `wkhtmltopdf` converts HTML to PDF and `wkhtmltoimage` converts HTML to images. Both run without a graphical desktop. The release fixes pagination, Unicode paths and memory growth, and keeps the old WebKit engine.

The `source-0.12.6.2` branch is based on upstream [0.12.6.x](https://github.com/wkhtmltopdf/wkhtmltopdf/tree/0.12.6.x). GitHub compares it with upstream `master` (`0.12.7-dev`) by default. The displayed commit gap does not measure missing stable updates.

## Downloads

[Download 0.12.6.4](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6.4) for installation commands, checksums, source code and upgrade notes.

| System | Package | Tool version |
| --- | --- | --- |
| Debian 13 | trixie DEB | 0.12.6.4 |
| Ubuntu 24.04 / 26.04 | noble / resolute DEB | 0.12.6.4 |
| AlmaLinux 9 / 10 | el9 / el10 RPM | 0.12.6.4 |
| Windows 11 | portable x64 ZIP | 0.12.6.4 |

Choose `arm64.deb` or `aarch64.rpm` for ARM64 Linux, and `amd64.deb` or `x86_64.rpm` for Intel/AMD Linux. Check the host with `uname -m`. Windows on ARM uses x64 emulation. There is no native Windows ARM64 build.

Linux packages install into `/usr`. The earlier compatibility packages used `/usr/local`, so update any script that calls `/usr/local/bin/wkhtmltopdf`. [Compatibility release 5](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6-compat.5) with the original upstream binaries stays available.

**Only render trusted HTML and resources.** This release retains the old WebKit engine, does not include security fixes for it and ignores TLS certificate errors. Read the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Docker

[Docker Hub](https://hub.docker.com/r/dalexhu/wkhtmltopdf) provides Debian 13 slim images for Linux AMD64 and ARM64. Use `0.12.6.4-r1` for the standard image or `0.12.6.4-r1-cjk` for Noto CJK fonts. The moving tags are `latest` and `latest-cjk`.

Both images include Noto Emoji, so ✅, ⚠ and 🔥 print as black outlines. Color emoji are not supported, and emoji made of several characters, such as flags, are not joined.

Convert a self-contained HTML file without mounting the host directory. The container runs as UID 10001. The host shell writes the output file.

```sh
docker run --rm -i --network none --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6.4-r1-cjk -q - - < report.html > report.pdf

docker run --rm -i --network none --read-only --tmpfs /tmp \
  --entrypoint wkhtmltoimage dalexhu/wkhtmltopdf:0.12.6.4-r1 \
  -q --format png - - < report.html > report.png
```

### Loading images and CSS

The examples above disable networking. Missing resources can still produce a successful exit code. Remove `-q` to see warnings and inspect the output.

**Online resources.** Allow network access only for trusted pages and resources. This example assumes an existing `reports-net` network with a reachable report service. Pass the page URL directly so relative paths resolve against it.

```sh
docker run --rm --network reports-net --read-only --tmpfs /tmp \
  dalexhu/wkhtmltopdf:0.12.6.4-r1-cjk \
  http://reports:8000/report.html - > report.pdf
```

For HTML on stdin, use absolute URLs or put `<base href="http://reports:8000/">` before resource references in `<head>`. Inside the container, `localhost` refers to the container itself.

**Offline resources.** Place the HTML, images and CSS in a dedicated `report-assets/` directory, preserving relative paths. Mount it read-only and allow local resources only under `/data`.

```sh
docker run --rm --network none --read-only --tmpfs /tmp \
  -v "$PWD/report-assets:/data:ro" \
  dalexhu/wkhtmltopdf:0.12.6.4-r1-cjk \
  --allow /data /data/report.html - > report.pdf

docker run --rm --network none --read-only --tmpfs /tmp \
  -v "$PWD/report-assets:/data:ro" --entrypoint wkhtmltoimage \
  dalexhu/wkhtmltopdf:0.12.6.4-r1 \
  --allow /data --format png /data/report.html - > report.png
```

### Verify signatures and build attestations

Each variant has a keyless Cosign signature on its multi-platform OCI index. The index includes an SPDX software bill of materials (SBOM) and SLSA build provenance for each platform. This signature covers the image index only. Standalone packages are outside its scope.

From the repository root, run the following with Cosign 3, Docker Buildx and jq. The script verifies the signature by digest, checks both platforms for attestations and prints a digest-pinned image reference for deployment.

```sh
./docker/verify.sh 0.12.6.4-r1 refs/tags/v0.12.6.4
./docker/verify.sh 0.12.6.4-r1-cjk refs/tags/v0.12.6.4
```

The second argument names the Git reference that published the image. Use `refs/heads/packaging-0.12.6` for the older `0.12.6-compat.5-r3` images. Provenance describes image assembly. The [source workflow](.github/workflows/source.yml) compiles the Debian package installed in the image.

## Rebuild the packages

[Build 0.12.6.4 from source](packaging/source/README.md) for Linux, Windows or, as an experiment, Apple Silicon.

The older compatibility scripts repackage pinned binaries from [upstream packaging](https://github.com/wkhtmltopdf/packaging). To build and test that Debian package, run the following from this repository on an x86-64 or ARM64 Docker host.

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

See the [workflow](.github/workflows/packages.yml) for other Linux targets. On Windows run `.\packaging\windows.ps1` in PowerShell. Outputs go into `dist/`.

## Maintenance and roadmap

We maintain the source builds, package dependencies, Docker images, fonts and compatibility tests. Package, image and tool versions differ. For example, `r1` in `0.12.6.4-r1` identifies an image revision. The tools report `0.12.6.4`.

Next we plan to expand multilingual font tests and evaluate signing standalone packages. These plans have no target release date.
