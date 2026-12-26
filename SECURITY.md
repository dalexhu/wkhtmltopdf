# Security policy / 安全政策

[Report a vulnerability privately](https://github.com/dalexhu/wkhtmltopdf/security/advisories/new) · [私密报告漏洞](https://github.com/dalexhu/wkhtmltopdf/security/advisories/new)

Use GitHub private vulnerability reporting for suspected security problems in packages, Docker images, dependencies or the release process. Do not post sensitive details in public issues or pull requests.

Include the exact asset name or image digest, OS and architecture, impact and minimal steps to reproduce. Use synthetic data. Remove credentials, internal URLs and customer documents.

## Scope and precautions

We review reports against the [latest release](https://github.com/dalexhu/wkhtmltopdf/releases/latest) and current [Docker images](https://hub.docker.com/r/dalexhu/wkhtmltopdf/tags). Older builds receive no routine backports. We cannot promise fixes for legacy Qt or WebKit.

- Render **only trusted HTML and resources**. Read the [upstream warning](https://wkhtmltopdf.org/downloads.html).
- Run without elevated privileges. For self-contained documents, disable networking, keep the filesystem read-only and use a temporary writable directory. Avoid mounting secrets or enabling broad local file access.
- Verify downloaded packages against the release’s `SHA256SUMS`. A checksum detects changes but does not authenticate the publisher. Pin Docker images by digest when reproducibility matters.

## 中文说明

如发现安装包、Docker 镜像、依赖或发布流程存在安全问题，请通过上方链接私密报告。不要在公开的 Issue 或 PR 中披露敏感细节。

请提供安装包全名或镜像摘要、操作系统及架构、影响范围和最小复现步骤。请使用模拟数据，移除凭据、内部链接和客户文件。

我们优先核实最新正式版和当前 Docker 镜像的问题。旧版本不常规回移补丁，无法承诺修复旧版 Qt 或 WebKit 的漏洞。

- **仅处理可信的 HTML 和资源**，请阅读[上游警告](https://wkhtmltopdf.org/downloads.html)。
- 使用普通用户运行。对于资源已内嵌的文档，建议禁用网络、使用只读文件系统并提供可写的临时目录。避免挂载密钥或开放大范围本地文件访问。
- 使用发布页的 `SHA256SUMS` 校验安装包。校验值可以发现文件变化，但不能验证发布者身份。需要复现相同环境时，请按摘要固定镜像。
