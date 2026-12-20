# wkhtmltopdf and wkhtmltoimage

This community fork packages the legacy patched Qt tools for x86-64 and ARM64 Linux systems and x64 Windows. Both command-line tools run headlessly.

[Download compatibility release 5](https://github.com/dalexhu/wkhtmltopdf/releases/tag/v0.12.6-compat.5) for installation commands, checksums, source code and [test results](https://github.com/dalexhu/wkhtmltopdf/actions/workflows/packages.yml).

| System | Asset | Engine |
| --- | --- | --- |
| Debian 13 | trixie DEB | 0.12.6.1 |
| Ubuntu 24.04 / 26.04 | noble / resolute DEB | 0.12.6.1 |
| AlmaLinux 9 / 10 | el9 / el10 RPM | 0.12.6.1 |
| Windows 11 | portable x64 ZIP | 0.12.6 |

Choose `arm64.deb` or `aarch64.rpm` for ARM64 Linux, and `amd64.deb` or `x86_64.rpm` for Intel/AMD Linux. Check the host with `uname -m`. Windows on ARM uses x64 emulation. There is no native Windows ARM64 build.

**Only render trusted HTML and resources.** This packaging update retains the old WebKit engine and does not include security fixes. Read the [upstream warning](https://wkhtmltopdf.org/downloads.html).

## Rebuild the packages

The scripts verify and repackage pinned binaries from [upstream packaging](https://github.com/wkhtmltopdf/packaging). To build and test the Debian package, run the following from this repository on an x86-64 or ARM64 Docker host.

```sh
docker run --rm -v "$PWD:/src" -w /src debian:13 bash packaging/linux.sh trixie
```

See the [workflow](.github/workflows/packages.yml) for other Linux targets. On Windows run `.\packaging\windows.ps1` in PowerShell. Outputs go into `dist/`. For engine builds use the matching Qt and packaging sources in the release source bundle.
