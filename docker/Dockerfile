FROM debian:13-slim AS base
ARG VERSION
ARG TARGETARCH
LABEL org.opencontainers.image.source="https://github.com/dalexhu/wkhtmltopdf" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.title="wkhtmltopdf with patched Qt"
RUN --mount=type=bind,source=packages,target=/packages \
    set -eu; test "$(dpkg --print-architecture)" = "$TARGETARCH"; \
    apt-get update; \
    apt-get install -y --no-install-recommends /packages/wkhtmltox_0.12.6.1-${VERSION##*.}.trixie_${TARGETARCH}.deb; \
    rm -rf /var/lib/apt/lists/*; \
    install -Dm644 /packages/NotoEmoji-Regular.ttf /usr/share/fonts/truetype/noto/NotoEmoji-Regular.ttf; \
    install -Dm644 /packages/NotoEmoji-LICENSE.txt /usr/share/doc/noto-emoji/LICENSE.txt; \
    fc-cache -f; \
    mkdir /data; chown 10001:10001 /data
ENV HOME=/tmp LANG=C.UTF-8
WORKDIR /data
ENTRYPOINT ["/usr/local/bin/wkhtmltopdf"]
CMD ["--help"]

FROM base AS cjk
RUN apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001

FROM base AS standard
USER 10001:10001
