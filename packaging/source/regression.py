"""Offline regression checks for the Linux source builds."""
import ctypes as c
import http.server
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import threading
import unittest
import zlib


def run(*args, data=None, status=0):
    result = subprocess.run(args, input=data, capture_output=True, timeout=20)
    if result.returncode != status:
        raise AssertionError((args, result.returncode, result.stderr[-600:]))
    return result


def png():
    def chunk(tag, contents):
        return (struct.pack(">I", len(contents)) + tag + contents
                + struct.pack(">I", zlib.crc32(tag + contents)))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 48, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff\0\0" * 64) * 48))
            + chunk(b"IEND", b""))


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.paths.append(self.path)
        if self.path.startswith("/missing"):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.end_headers()
        self.wfile.write(png())

    def log_message(self, *args):
        pass


class Regression(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.pdf = self.dir / "out.pdf"

    def server(self):
        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        server.paths = []
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self.paths = server.paths
        return f"http://127.0.0.1:{server.server_port}"

    def test_default_header_help(self):
        help_text = b" ".join(run("wkhtmltopdf", "-H").stdout.split())
        self.assertIn(b"--header-left '[webpage]' --header-right '[page]/[toPage]' "
                      b"--margin-top 2cm --header-line", help_text)

    def test_copies(self):
        for flag, order in (("--collate", b"ABAB"), ("--no-collate", b"AABB")):
            run("wkhtmltopdf", "-q", "--copies", "2", flag, "docker/tests/basic.html",
                "docker/tests/second.html", self.pdf)
            pages = run("pdftotext", self.pdf, "-").stdout.split(b"\f")
            self.assertEqual([re.findall(rb"Report ([AB])", p) for p in pages if p.strip()],
                             [[bytes([ch])] for ch in order])

    def test_trailing_rowspan(self):
        # The final span extends beyond the explicit rows. WebKit can have
        # grid entries without a row renderer when paginating this table.
        html = "<style>body{margin:0}table{border-collapse:collapse}td{height:40px}</style><table>"
        html += "".join(f"<tr><td>R{i:02}</td></tr>" for i in range(1, 21))
        html += '<tr><td rowspan="3">R21</td></tr></table>'
        run("wkhtmltopdf", "-q", "--page-height", "100mm", "--page-width", "90mm",
            "-", self.pdf, data=html.encode())
        text = run("pdftotext", self.pdf, "-").stdout
        self.assertGreater(len([p for p in text.split(b"\f") if p.strip()]), 1)
        self.assertEqual(re.findall(rb"R[0-9]+", text),
                         [f"R{i:02}".encode() for i in range(1, 22)])

    def test_header(self):
        header = self.dir / "header.html"
        offsets = []
        for height in (96, 192):
            header.write_text("<!doctype html><body style='margin:0'>"
                              f"<p style='margin:0;line-height:{height}px'>HEAD</p></body>")
            run("wkhtmltopdf", "-q", "--header-html", header, "-", self.pdf,
                data=b"<p>BODY</p>")
            bbox = run("pdftotext", "-bbox", self.pdf, "-").stdout
            self.assertIn(b">HEAD</word>", bbox)
            offsets.append(float(re.search(rb'yMin="([\d.]+)"[^>]+>BODY<', bbox)[1]))
        # 96 CSS px at the default WebKit shrink factor of 0.8.
        self.assertAlmostEqual(offsets[1] - offsets[0], 72 * 0.8, delta=2)

    def test_outline(self):
        run("wkhtmltopdf", "-q", "-", self.pdf, data=b"<h1>Heading</h1>")
        pdf = self.pdf.read_bytes()
        self.assertTrue(re.search(rb"\[\d+ 0 R /XYZ", pdf), "missing page reference")
        self.assertNotRegex(pdf, rb"\[\d+ /XYZ")

    def test_print_media(self):
        origin = self.server()
        html = ("<style>div{width:64px;height:48px}@media print {"
                f"div{{background-image:url({origin}/logo.png)}}"
                "span{display:none}}</style><div></div><span>SCREEN</span><p>TEST</p>")
        for flag in ("--no-print-media-type", "--print-media-type"):
            self.paths.clear()
            run("wkhtmltopdf", "-q", flag, "-", self.pdf, data=html.encode())
            printing = flag == "--print-media-type"
            text = run("pdftotext", self.pdf, "-").stdout
            self.assertIn(b"TEST", text)
            self.assertEqual(b"SCREEN" in text, not printing)
            images = run("pdfimages", "-list", self.pdf).stdout
            self.assertEqual(bool(re.search(rb"image\s+64\s+48\s+", images)), printing)
            self.assertEqual("/logo.png" in self.paths, printing)

    def test_svg(self):
        origin = self.server()
        for path in ("/missing.svg?v=1", "/missing.v2.SVG?v=1.0"):
            html = f'<img src="{origin}{path}">'.encode()
            for mode, code in (("abort", 1), ("ignore", 0)):
                run("wkhtmltopdf", "-q", "--load-media-error-handling", mode,
                    "-", self.pdf, data=html, status=code)
                self.assertIn(path, self.paths)
                self.paths.clear()

    def test_image_temp(self):
        output = run("env", f"TMPDIR={self.dir}", "wkhtmltoimage", "-q",
                     "--format", "png", "-", "-", data=b"<p>stdin</p>")
        self.assertTrue(output.stdout.startswith(b"\x89PNG"))
        self.assertEqual(list(self.dir.glob("wktemp*.html")), [])

    def test_logging(self):
        html = (f'<img src="{self.server()}/logo.png?key=secret123">'
                '<script>console.log("JS_MARKER")</script>').encode()
        for app in ("wkhtmltopdf", "wkhtmltoimage"):
            args = [] if app == "wkhtmltopdf" else ["--format", "png"]
            for level in ("debug", "info", "warn"):
                err = run(app, "--log-level", level, "--debug-javascript", *args,
                          "-", "-", data=html).stderr
                self.assertEqual(b"Debug: Creating request" in err, level == "debug")
                self.assertEqual(b"JS_MARKER" in err, level != "warn")
                self.assertNotIn(b"secret123", err)

    def settings(self, app, kind, name, value, alias=None):
        lib = c.CDLL("libwkhtmltox.so")
        create = getattr(lib, f"{app}_create_{kind}_settings")
        create.restype = c.c_void_p
        obj = c.c_void_p(create())
        self.assertTrue(obj)
        self.addCleanup(getattr(lib, f"{app}_destroy_{kind}_settings"), obj)
        setter = getattr(lib, f"{app}_set_{kind}_setting")
        getter = getattr(lib, f"{app}_get_{kind}_setting")
        buf = c.create_string_buffer(32)
        self.assertEqual(setter(obj, name, value), 1)
        for key in (name, alias) if alias else (name,):
            self.assertEqual(getter(obj, key, buf, len(buf)), 1)
            self.assertEqual(buf.value, value)

    def test_media_error_policy(self):
        for app, kind, prefix in (("wkhtmltopdf", "object", b"load."),
                                  ("wkhtmltoimage", "global", b"loadPage.")):
            for mode in (b"abort", b"ignore", b"skip"):
                with self.subTest(app=app, mode=mode):
                    self.settings(app, kind, prefix + b"mediaLoadErrorHandling", mode)

    def test_smart_width(self):
        self.settings("wkhtmltoimage", "global", b"smartWidth", b"false")

    def test_media_alias(self):
        self.settings("wkhtmltopdf", "object", b"web.printMediaType", b"true",
                      b"load.printMediaType")


if __name__ == "__main__":
    unittest.main(verbosity=2)
