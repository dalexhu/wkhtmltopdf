"""Check TLS transport, subresource loading and PDF text on loopback only.

The throwaway certificate exercises wkhtmltopdf's existing SSL error handling.
This test makes no assertion about certificate trust.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading

import pymupdf


def check(binary, openssl, version):
    requests = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests[self.path] = self.connection.version()
            resources = {
                "/report": ("text/html; charset=utf-8",
                            '<meta charset="utf-8"><p id="result">Missing</p>'
                            '<script src="/data.js"></script>'),
                "/data.js": ("application/javascript; charset=utf-8",
                             'document.getElementById("result").textContent="HTTPS 中文报表 123";'),
            }
            if self.path not in resources:
                self.send_error(404)
                return
            mime, body = resources[self.path]
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.end_headers()
            self.wfile.write(body.encode())

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        key, cert, output = root / "key.pem", root / "cert.pem", root / "result.pdf"
        subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-days", "1", "-subj", "/CN=localhost", "-addext",
                        "subjectAltName=IP:127.0.0.1", "-keyout", key, "-out", cert],
                       stderr=subprocess.PIPE, check=True, timeout=15)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = context.maximum_version = version
        context.load_cert_chain(cert, key)
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.socket = context.wrap_socket(server.socket, server_side=True)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"https://127.0.0.1:{server.server_port}/report"
                subprocess.run([binary, "-q", url, output], check=True, timeout=20)
            finally:
                server.shutdown()
                worker.join()
        print(version.name, requests)
        if not {"/report", "/data.js"}.issubset(requests):
            raise ValueError("Missing HTTPS request")
        with pymupdf.open(output) as pdf:
            if len(pdf) != 1 or "HTTPS中文报表123" not in "".join(pdf[0].get_text().split()):
                raise ValueError("Incorrect content from HTTPS script")


if __name__ == "__main__":
    for protocol in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
        check(sys.argv[1], sys.argv[2], protocol)
