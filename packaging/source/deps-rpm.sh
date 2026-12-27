#!/bin/bash
set -euo pipefail
dnf -y --enablerepo=crb install gcc gcc-c++ make perl-core python3 \
  fontconfig-devel freetype-devel libjpeg-turbo-devel libpng-devel openssl-devel \
  libX11-devel libXext-devel libXrender-devel zlib-devel ca-certificates git file \
  poppler-utils dejavu-sans-fonts pkgconf-pkg-config gzip binutils rpm-build which diffutils tar
