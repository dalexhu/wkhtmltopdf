#!/bin/bash
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends gcc-12 g++-12 make libc6-dev perl python3 \
  libfontconfig-dev libfreetype-dev libjpeg-dev libpng-dev libssl-dev libx11-dev \
  libxext-dev libxrender-dev zlib1g-dev ca-certificates curl git file poppler-utils \
  fonts-dejavu-core pkg-config gzip binutils
for tool in gcc g++; do ln -sf "/usr/bin/$tool-12" "/usr/local/bin/$tool"; done
ln -sf /usr/bin/gcc-12 /usr/local/bin/cc
ln -sf /usr/bin/g++-12 /usr/local/bin/c++
