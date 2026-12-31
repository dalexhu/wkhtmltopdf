"""Offline regression checks for the Linux source builds."""
import base64
import ctypes as c
import http.server
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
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


# Runs in its own process because the library keeps state until the process exits.
RESTART = r"""
import ctypes as c
from pathlib import Path
import sys
import threading

lib, out = c.CDLL(sys.argv[1]), Path(sys.argv[2])
html = sys.stdin.buffer.read()
for name in ("wkhtmltopdf_create_global_settings", "wkhtmltopdf_create_object_settings",
             "wkhtmltopdf_create_converter", "wkhtmltoimage_create_global_settings",
             "wkhtmltoimage_create_converter"):
    getattr(lib, name).restype = c.c_void_p


def save(app, converter, path):
    data = c.POINTER(c.c_ubyte)()
    get_output = getattr(lib, app + "_get_output")
    get_output.restype = c.c_long
    assert getattr(lib, app + "_convert")(converter) == 1
    size = get_output(converter, c.byref(data))
    path.write_bytes(c.string_at(data, size))
    getattr(lib, app + "_destroy_converter")(converter)


for cycle in range(3):
    assert lib.wkhtmltopdf_init(0) == 1
    pdf = c.c_void_p(lib.wkhtmltopdf_create_converter(
        c.c_void_p(lib.wkhtmltopdf_create_global_settings())))
    lib.wkhtmltopdf_add_object(
        pdf, c.c_void_p(lib.wkhtmltopdf_create_object_settings()), html)
    save("wkhtmltopdf", pdf, out / f"{cycle}.pdf")
    settings = c.c_void_p(lib.wkhtmltoimage_create_global_settings())
    assert lib.wkhtmltoimage_set_global_setting(settings, b"fmt", b"png") == 1
    image = c.c_void_p(lib.wkhtmltoimage_create_converter(settings, html))
    save("wkhtmltoimage", image, out / f"{cycle}.png")
    assert lib.wkhtmltopdf_deinit() == 1

# Events are delivered on the first thread only, so another one must be refused.
refused = []
thread = threading.Thread(target=lambda: refused.append(lib.wkhtmltopdf_init(0)))
thread.start()
thread.join()
assert refused == [0]

# The Qt application outlives shutdown, so its code must stay loaded.
if sys.platform.startswith("linux"):
    import _ctypes
    _ctypes.dlclose(lib._handle)
    assert "libwkhtmltox" in Path("/proc/self/maps").read_text()
"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.paths.append(self.path)
        if self.path == "/cookie":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Set-Cookie", "report=sample; Path=/")
            self.end_headers()
            self.wfile.write(b"<p>Cookie test</p>")
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/missing")
            self.end_headers()
            return
        if self.path.startswith("/missing"):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.end_headers()
        self.wfile.write(png())

    def do_POST(self):
        self.server.paths.append(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<p>Posted</p>")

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

    def test_shared_cookie_jar(self):
        origin = self.server()
        jar = self.dir / "cookies.txt"
        run("wkhtmltopdf", "--cookie-jar", jar, origin + "/cookie",
            origin + "/cookie", self.pdf)
        self.assertIn(b"report=sample", jar.read_bytes())
        self.assertEqual(run("pdftotext", self.pdf, "-").stdout.count(b"Cookie test"), 2)

    def unicode_file(self, name, text):
        # Neither script exists in the Windows Western code page.
        directory = self.dir / "\u62a5\u8868 \u0416\u0443\u043a"
        directory.mkdir(exist_ok=True)
        path = directory / ("\u6587\u4ef6 \u0416\u0443\u043a " + name)
        if text is not None:
            path.write_text(text, encoding="utf-8")
        return path

    def pdf_text(self, *args, data=b"<p class='drop'>DROP</p><h1>BODY</h1>"):
        with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
            run("wkhtmltopdf", "-q", *args, "-", self.pdf, data=data)
        return run("pdftotext", self.pdf, "-").stdout.decode()

    def test_unicode_option_paths(self):
        header = self.unicode_file("header.html", "<!doctype html><p>HEADER-FILE</p>")
        style = self.unicode_file("style.css", ".drop{display:none}")
        outline = self.unicode_file("outline.xml", None)
        text = self.pdf_text("--header-html", header, "--margin-top", "30mm",
                             "--user-style-sheet", style, "--dump-outline", outline)
        self.assertIn("HEADER-FILE", text)
        self.assertIn("BODY", text)
        self.assertNotIn("DROP", text)
        self.assertIn("BODY", outline.read_text(encoding="utf-8"))

        with self.subTest(option="--footer-html"):
            self.assertIn("HEADER-FILE", self.pdf_text("--footer-html", header, "--margin-bottom", "30mm"))

        with self.subTest(option="--allow"):
            script = self.unicode_file("script.js", "document.body.innerHTML='ALLOWED'")
            page = self.dir / "page.html"
            page.write_text(f"<p>BLOCKED</p><script src='{script.as_uri()}'></script>")
            for args, expected in (((), "BLOCKED"), (("--allow", script.parent), "ALLOWED")):
                with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
                    run("wkhtmltopdf", "-q", "--load-media-error-handling", "ignore",
                        *args, page, self.pdf)
                self.assertEqual(run("pdftotext", self.pdf, "-").stdout.strip().decode(), expected)

        with self.subTest(option="--xsl-style-sheet"):
            xsl = self.unicode_file("toc.xsl", """<xsl:stylesheet version="2.0"
                xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template match="/">
                <html><body><p>CUSTOM-TOC</p></body></html></xsl:template></xsl:stylesheet>""")
            page.write_text("<h1>BODY</h1>")
            with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
                run("wkhtmltopdf", "-q", "toc", "--xsl-style-sheet", xsl, page, self.pdf)
            self.assertIn(b"CUSTOM-TOC", run("pdftotext", self.pdf, "-").stdout)

        base = self.server()
        with self.subTest(option="--cookie-jar"):
            jar = self.unicode_file("cookies.txt", None)
            with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
                run("wkhtmltopdf", "-q", "--cookie-jar", jar, base + "/cookie", self.pdf)
            self.assertIn("report=sample", jar.read_text())
        with self.subTest(option="--post-file"):
            upload = self.unicode_file("upload.txt", "UPLOADED")
            with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
                run("wkhtmltopdf", "-q", "--post-file", "report", upload, base + "/post", self.pdf)
            body = b"".join(p for p in self.paths if isinstance(p, bytes))
            self.assertIn(b"UPLOADED", body)
            self.assertIn(upload.name.encode(), body)

    def test_unicode_option_text(self):
        # The bundled fonts cover Cyrillic but not Chinese.
        word = "\u0416\u0443\u043a"
        text = self.pdf_text("--title", word, "--header-left", "L" + word,
                             "--header-right", "[key]", "--replace", "key", "R" + word,
                             "--run-script", f"document.body.innerHTML='S{word}'")
        for expected in ("L" + word, "R" + word, "S" + word):
            with self.subTest(expected=expected[0]):
                self.assertIn(expected, text)
        self.assertIn(b"\xfe\xff" + word.encode("utf-16-be"), self.pdf.read_bytes())

    def test_unicode_batch_options(self):
        # Process options apply to every line. The line itself uses the local encoding.
        header = self.unicode_file("header.html", "<!doctype html><p>HEADER-FILE</p>")
        page = self.dir / "page.html"
        page.write_text("<p>BODY</p>")
        with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
            run("wkhtmltopdf", "-q", "--read-args-from-stdin", "--margin-top", "30mm",
                "--header-html", header, data=f'"{page.as_posix()}" "{self.pdf.as_posix()}"\n'.encode())
        text = run("pdftotext", self.pdf, "-").stdout
        self.assertIn(b"HEADER-FILE", text)
        self.assertIn(b"BODY", text)

    def test_unicode_image_options(self):
        style = self.unicode_file("style.css", "body{height:300px}")
        page = self.dir / "page.html"
        page.write_text("<style>*{margin:0}</style><p>BODY</p>")
        sizes = []
        for args in ((), ("--user-style-sheet", style)):
            output = self.dir / "out.png"
            with mock.patch.dict(os.environ, LC_ALL="C.UTF-8"):
                run("wkhtmltoimage", "-q", *args, page, output)
            sizes.append(struct.unpack(">I", output.read_bytes()[20:24])[0])
        self.assertLess(sizes[0], 300)
        self.assertGreaterEqual(sizes[1], 300)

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

    def test_nested_property_iteration(self):
        # Clone paths as a signature renderer does. Check every coordinate so
        # skipping the rest of an enumeration cannot silently pass this test.
        html = b"""<!doctype html><body>pending<script>
        function copy(value) {
            if (typeof value !== 'object') return value;
            var result = [];
            for (var key in value)
                result[key] = copy(value[key]);
            return result;
        }
        window.onload = function () {
            for (var round = 0; round < 3; ++round) {
                var points = [];
                for (var i = 0; i < 80000; ++i)
                    points.push(['L', i, i % 13]);
                var clone = copy(points);
                if (clone.length !== points.length) return;
                for (var j = 0; j < clone.length; ++j)
                    if (!clone[j] || clone[j][0] !== 'L' ||
                        clone[j][1] !== j || clone[j][2] !== j % 13) return;
            }
            document.body.innerHTML = 'ITERATION-PASS';
        };
        </script>"""
        run("wkhtmltopdf", "-q", "-", self.pdf, data=html)
        self.assertEqual(run("pdftotext", self.pdf, "-").stdout.strip(), b"ITERATION-PASS")

    def table_pages(self, rules, span=False):
        html = "<style>body{margin:0}table{border-collapse:collapse}td{height:40px}</style><table>"
        for i in range(1, 22):
            extra = ' rowspan="3"' if span and i == 21 else ""
            rule = rules.get(i, "auto")
            html += f'<tr style="page-break-before:{rule}"><td{extra}>R{i:02}</td></tr>'
        run("wkhtmltopdf", "-q", "--javascript-delay", "0", "--page-height", "100mm",
            "--page-width", "90mm", "-", self.pdf, data=(html + "</table>").encode())
        text = run("pdftotext", self.pdf, "-").stdout
        pages = [[int(n) for n in re.findall(rb"R([0-9]+)", p)]
                 for p in text.rstrip(b"\f").split(b"\f")]
        self.assertGreater(len(pages), 1)
        self.assertTrue(all(pages), pages)
        self.assertEqual(sum(pages, []), list(range(1, 22)))
        return pages

    def square_pages(self, html):
        run("wkhtmltopdf", "-q", "--javascript-delay", "0", "--page-height", "100mm",
            "--page-width", "100mm", "-T", "0", "-B", "0", "-L", "0", "-R", "0",
            "-", self.pdf, data=html.encode())
        text = run("pdftotext", self.pdf, "-").stdout
        return [page.split() for page in text.split(b"\f")[:-1]]

    def test_exact_fit_table(self):
        # At the default print scale a 100 mm page holds 471 CSS pixels.
        for height, following, expected in (
            (370, "", [[b"start", b"end"]]),
            (371, "", [[b"start", b"end"]]),
            (372, "", [[b"start"], [b"end"]]),
            (371, "<tr><td>after</td></tr>", [[b"start", b"end"], [b"after"]]),
        ):
            with self.subTest(height=height, following=bool(following)):
                html = ("<style>*{margin:0;padding:0;border:0}table{border-spacing:0}</style>"
                        "<table><tr><td style='height:100px'>start</td></tr>"
                        f"<tr><td style='height:{height}px'>end</td></tr>{following}</table>")
                self.assertEqual(self.square_pages(html), expected)

    def test_bottom_margin_pagination(self):
        # The final eight pixels of body margin would spill onto page two.
        for extra, expected in (
            ("", [[b"start"]]),
            ("<div style='page-break-before:always'>last</div>", [[b"start"], [b"last"]]),
            ("<div style='position:absolute;top:473px'>last</div>", [[b"start"], [b"last"]]),
            ("<div style='height:12px;background:red'></div>", [[b"start"], []]),
        ):
            with self.subTest(extra=extra):
                html = ("<style>body{margin:0 0 8px}</style><body>"
                        f"<div style='height:466px'>start</div>{extra}</body>")
                self.assertEqual(self.square_pages(html), expected)

    def test_nested_table_keeps_last_row(self):
        # A preceding table pushes the next table down after its initial layout.
        # Count every caption, including the one just before the outer footer.
        for height in (424, 471, 800):
            rows = "".join(
                '<tr style="page-break-inside:avoid"><td style="page-break-inside:avoid">'
                f'<div style="height:{height + (i % 3) * 10}px"></div>'
                f'<table><tr><td>ROW{i}END</td></tr></table></td></tr>' for i in range(6))
            html = ('<style>table{border-spacing:0}td{padding:0}</style>'
                    '<table><tr><td><div style="height:1190px">TOP</div></td></tr>'
                    '<tr><td><table><tr><td><div style="height:400px">First</div>'
                    '</td></tr></table></td></tr>'
                    f'<tr><td><table>{rows}</table></td></tr>'
                    '<tr><td><div style="height:640px">LAST</div></td></tr></table>')
            run("wkhtmltopdf", "-q", "--javascript-delay", "0", "-", self.pdf, data=html.encode())
            text = run("pdftotext", "-raw", self.pdf, "-").stdout
            self.assertEqual(re.findall(rb"ROW(\d+)END", text),
                             [str(i).encode() for i in range(6)], height)
            self.assertEqual(text.count(b"LAST"), 1)

    def test_nested_table_in_shared_row_keeps_last_row(self):
        # Sibling cells and rowspans must grow with the repaginated nested table.
        def nested(height, tag, count):
            return "<table>" + "".join(
                '<tr style="page-break-inside:avoid"><td style="page-break-inside:avoid">'
                f'<div style="height:{height + (i % 3) * 10}px"></div>'
                f'<table><tr><td>{tag}{i}END</td></tr></table></td></tr>' for i in range(count)) + "</table>"

        for height in (424, 471, 800):
            first = nested(height, "ROW", 6)
            second = nested(height + 37, "COL", 5)
            for name, top, rows in (
                ("left", "<td>SIDE</td>", f"<tr><td>{first}</td><td>SIDE</td></tr>"),
                ("both", "<td>SIDE</td>", f"<tr><td>{first}</td><td>{second}</td></tr>"),
                ("side rowspan", '<td rowspan="3">SIDE</td>', f"<tr><td>{first}</td></tr>"),
                ("nested rowspan", "<td>SIDE</td>",
                 f'<tr><td rowspan="2">{first}</td><td>{second}</td></tr><tr><td>SIDE</td></tr>'),
            ):
                with self.subTest(height=height, layout=name):
                    html = ('<style>table{border-spacing:0}td{padding:0 4px}</style>'
                            f'<table><tr><td><div style="height:1190px">TOP</div></td>{top}</tr>'
                            '<tr><td><div style="height:400px">First</div></td></tr>'
                            f'{rows}<tr><td><div style="height:640px">LAST</div></td></tr></table>')
                    run("wkhtmltopdf", "-q", "--javascript-delay", "0", "-", self.pdf, data=html.encode())
                    text = run("pdftotext", "-raw", self.pdf, "-").stdout
                    found = re.findall(rb"(?:ROW|COL|SIDE|LAST)(?:\d+END)?", text)
                    self.assertCountEqual(found, re.findall(
                        rb"(?:ROW|COL|SIDE|LAST)(?:\d+END)?", html.encode()))

    def test_overflowing_image_stays_in_row(self):
        # A drawing taller than its box must not leave the rest of its row behind.
        def row(n, before, height):
            return (f"<tr><td>NAME{n}</td><td><table><tr><th>X{n}</th><td>"
                    f"<div style='width:64px;height:{height}px'>{before}"
                    "<svg xmlns='http://www.w3.org/2000/svg' width='200' height='60'>"
                    f"<text x='5' y='12'>SIGN{n}</text></svg></div></td></tr></table></td></tr>")

        # In the nested layouts the middle row changes page after the first layout.
        plain = "<div style='height:{}px'>top</div>{}"
        nested = ("<table><tr><td><div style='height:300px'>top</div></td></tr>"
                  "<tr><td><div style='height:{}px'>middle</div></td></tr><tr><td>{}</td></tr></table>")
        words = [b"NAME1", b"X1", b"SIGN1", b"NAME2", b"X2", b"SIGN2"]
        for layout, before, height, start in (
            (nested, "", 16, 372), (nested, "<p>note</p>", 60, 308), (plain, "<p>note</p>", 60, 316),
        ):
            for top in range(start, start + 33, 8):
                with self.subTest(nested=layout is nested, height=height, top=top):
                    table = f"<table>{row(1, before, height)}{row(2, before, height)}</table>"
                    pages = self.square_pages(
                        "<!DOCTYPE html><style>*{margin:0;padding:0}table{border-spacing:2px}</style>"
                        + layout.format(top, table))
                    self.assertCountEqual([w for page in pages for w in page if w in words], words)
                    for page in pages:
                        for n in (b"1", b"2"):
                            found = {name + n in page for name in (b"NAME", b"X", b"SIGN")}
                            self.assertEqual(len(found), 1, pages)

    def test_moved_row_drops_unused_space(self):
        # A nested table can cross a page only until its row reaches the final position.
        # A row that keeps the space added there is too tall, and its cells do not line up.
        rows = "".join(
            f"<tr><td>NAME{n}</td><td><table><tr><th>X{n}</th><td>"
            "<div style='width:64px;height:120px'>box</div></td></tr></table></td></tr>"
            for n in (1, 2, 3))
        for top in range(480, 821, 40):
            with self.subTest(top=top):
                run("wkhtmltopdf", "-q", "-s", "Letter", "-", self.pdf, data=(
                    "<!DOCTYPE html><style>*{margin:0;padding:0}</style>"
                    "<table><tr><td><div style='height:372px'>top</div></td></tr>"
                    f"<tr><td><div style='height:{top}px'>middle</div></td></tr>"
                    f"<tr><td><table>{rows}</table></td></tr></table>").encode())
                pages = run("pdftotext", "-bbox", self.pdf, "-").stdout.split(b"<page ")[1:]
                words = {word.decode(): (number, float(y)) for number, page in enumerate(pages)
                         for y, word in re.findall(rb'yMin="([\d.]+)"[^>]*>(\w+)</word>', page)}
                names = [words[f"NAME{n}"] for n in (1, 2, 3)]
                for n, (page, y) in enumerate(names, 1):
                    self.assertEqual(words[f"X{n}"][0], page)
                    self.assertAlmostEqual(words[f"X{n}"][1], y, delta=2)
                heights = [b[1] - a[1] for a, b in zip(names, names[1:]) if a[0] == b[0]]
                for height in heights:
                    self.assertAlmostEqual(height, heights[0], delta=2)

    def test_trailing_rowspan(self):
        # An implicit grid row can lack a RenderTableRow.
        self.assertEqual(self.table_pages({}, span=True), self.table_pages({}))

    def test_table_breaks(self):
        normal = self.table_pages({})
        boundary = normal[1][0]
        self.assertEqual(self.table_pages({4: "always"}, span=True)[1][0], 4)
        self.assertEqual(self.table_pages({boundary: "avoid"})[1][:2],
                         [boundary - 1, boundary])
        chain = {boundary - 1: "avoid", boundary: "avoid"}
        self.assertEqual(self.table_pages(chain)[1][:3], [boundary - 2, boundary - 1, boundary])
        self.table_pages({n: "avoid" for n in range(2, 22)})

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

    def test_subset_order_and_text(self):
        # Both runs introduce the same glyphs. Their subset codes must agree
        # without changing the text or reassigning codes on the second page.
        maps = []
        for word in ("ZBACZA", "ABCZZA"):
            html = ("<style>body{font-family:DejaVu Sans}</style>" + word +
                    "<p style='page-break-before:always'>AZYXB</p>")
            run("wkhtmltopdf", "-q", "-", self.pdf, data=html.encode())
            text = run("pdftotext", self.pdf, "-").stdout.split()
            self.assertEqual(text, [word.encode(), b"AZYXB"])
            maps.append(re.findall(rb"beginbfrange(.*?)endbfrange", self.pdf.read_bytes(), re.S))
        self.assertTrue(maps[0])
        self.assertEqual(*maps)

    def test_network_policies(self):
        origin = self.server()
        url = origin + "/missing?token=private"
        for policy in ("abort", "ignore", "skip"):
            with self.subTest(policy=policy):
                result = run("wkhtmltopdf", "--load-error-handling", policy, "-", self.pdf,
                             data=f'<img src="{url}"><p>BODY</p>'.encode(),
                             status=1 if policy == "abort" else 0)
                self.assertIn("/missing?token=private", self.paths)
                self.paths.clear()
                if policy != "abort":
                    self.assertIn(f"({policy})".encode(), result.stderr)
                    self.assertNotIn(b"token=private", result.stderr)
                    self.assertIn(b"BODY", run("pdftotext", self.pdf, "-").stdout)

    def test_denied_local_media(self):
        image = self.dir / "private.png"
        image.write_bytes(png())
        for policy in ("abort", "ignore", "skip"):
            result = run("wkhtmltopdf", "--load-media-error-handling", policy, "-", self.pdf,
                         data=f'<img src="{image.as_uri()}"><p>BODY</p>'.encode(),
                         status=1 if policy == "abort" else 0)
            self.assertIn(b"Blocked access", result.stderr)
            self.assertNotIn(b"ProtocolUnknownError", result.stderr)
            # Cocoa paints a 16x16 missing-image icon. Reject the actual 64x48 fixture.
            images = run("pdfimages", "-list", self.pdf).stdout
            self.assertNotRegex(images, rb"image\s+64\s+48\s+")

    def test_link_targets(self):
        source = self.dir / "links.html"
        source.write_text("""<meta charset="utf-8">
            <a href="#中文">raw</a><a href="#%E4%B8%AD%E6%96%87">encoded</a>
            <a href="#x%22y">quote</a><a href="#dup">duplicate</a>
            <a href="https://example.org/a%2Fb?q=a%26b">external</a>
            <a name="dup">earlier</a><h1 style="page-break-before:always" id="中文">chapter</h1>
            <p id='x"y'>quoted</p><p id="dup">later</p>""", encoding="utf-8")
        run("wkhtmltopdf", "-q", "--no-outline", source, self.pdf)
        pdf = self.pdf.read_bytes()
        self.assertEqual(pdf.count(b"/Dest /"), 4)
        self.assertIn(b"/URI (https://example.org/a%2Fb?q=a%26b)", pdf)
        dests = [row for row in run("pdfinfo", "-dests", self.pdf).stdout.splitlines()
                 if b"links.html#" in row]
        self.assertEqual(len(dests), 3)
        self.assertTrue(all(row.split()[0] == b"2" for row in dests), dests)

    def test_toc_destinations(self):
        html = '<meta charset="utf-8"><h1>Résumé</h1><h2 style="page-break-before:always">Chapter</h2>'
        run("wkhtmltopdf", "-q", "toc", "-", self.pdf, data=html.encode())
        pages = run("pdftotext", self.pdf, "-").stdout.decode().split("\f")
        self.assertIn("Résumé", pages[0])
        self.assertIn("Chapter", pages[0])
        targets = run("pdfinfo", "-dests", self.pdf).stdout
        links = re.findall(rb"^/Dest /(__WKANCHOR_\d+)", self.pdf.read_bytes(), re.M)
        destinations = {name: int(page) for page, name in
                        re.findall(rb'^\s*(\d+) .*?"(__WKANCHOR_\d+)"', targets, re.M)}
        self.assertTrue({2, 3}.issubset({destinations[name] for name in links}))

    def test_cross_document_fragments(self):
        source = self.dir / "first.html"
        target = self.dir / "cross file.html"
        source.write_text("""<meta charset="utf-8">
            <a href="cross%20file.html#章一">one</a>
            <a href="cross%20file.html#%E6%97%A7%E5%90%8D">two</a>
            <a href="cross%20file.html#100%2525">three</a>
            <a href="cross%20file.html#a%20b">four</a>""", encoding="utf-8")
        target.write_text("""<meta charset="utf-8"><p id="章一">first</p>
            <div style="page-break-before:always"><a name="旧名">legacy</a>
            <p id="100%25">percent</p><p id="a b">space</p></div>""", encoding="utf-8")
        run("wkhtmltopdf", "-q", source, target, self.pdf)
        self.assertEqual(self.pdf.read_bytes().count(b"/Dest /"), 4)
        dests = run("pdfinfo", "-dests", self.pdf).stdout
        self.assertEqual(sorted(row.split()[0] for row in dests.splitlines()
                                if b"cross%20file.html#" in row), [b"2", b"3", b"3", b"3"])
        run("wkhtmltopdf", "-q", "--disable-internal-links", source, target, self.pdf)
        self.assertNotIn(b"/Dest /", self.pdf.read_bytes())

    @unittest.skipUnless(os.environ.get("WK_TEST_CJK"), "requires Noto Sans CJK")
    def test_cjk_toc_text(self):
        html = """<meta charset="utf-8"><style>body{font-family:'Noto Sans CJK SC'}</style>
            <h1>中文标题</h1><p>大坝安全监测报告 水位 米</p>"""
        run("wkhtmltopdf", "-q", "toc", "-", self.pdf, data=html.encode())
        pages = run("pdftotext", self.pdf, "-").stdout.decode().split("\f")
        self.assertIn("中文标题", "".join(pages[0].split()))
        self.assertIn("中文标题大坝安全监测报告水位米", "".join(pages[1].split()))

    def test_skip_failed_document(self):
        origin = self.server()
        good = self.dir / "good.html"
        good.write_text("<p>KEPT</p>")
        for path in ("/missing", "/redirect"):
            with self.subTest(path=path):
                run("wkhtmltopdf", "-q", "--load-error-handling", "skip",
                    origin + path, good, self.pdf)
                text = run("pdftotext", self.pdf, "-").stdout
                self.assertEqual(text.split(), [b"KEPT"])
                self.assertEqual(text.count(b"\f"), 1)

    def test_outline(self):
        run("wkhtmltopdf", "-q", "-", self.pdf, data=b"<h1>Heading</h1>")
        pdf = self.pdf.read_bytes()
        self.assertTrue(re.search(rb"\[\d+ 0 R /XYZ", pdf), "missing page reference")
        self.assertNotRegex(pdf, rb"\[\d+ /XYZ")

    def test_repeated_image(self):
        image = self.dir / "red.png"
        image.write_bytes(png())
        html = '<img src="red.png"><img src="red.png">'
        page = self.dir / "images.html"
        page.write_text(html)
        for flags in ([], ["--grayscale"]):
            run("wkhtmltopdf", "-q", "--allow", self.dir, *flags, page, self.pdf)
            raster = run("pdftoppm", "-r", "96", self.pdf).stdout
            self.assertTrue(raster.startswith(b"P6"))
            pixels = raster.split(b"\n", 3)[3]
            if flags:
                self.assertGreater(sum(1 for r, g, b in struct.iter_unpack("BBB", pixels)
                                       if r == g == b and 0 < r < 200), 2500)
            else:
                self.assertGreater(pixels.count(b"\xff\x00\x00"), 2500)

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
        lib = c.CDLL(os.environ.get("WK_TEST_LIBRARY", "libwkhtmltox.so"))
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

    def test_library_restart(self):
        """Styles, scripts and images must still work after shutdown and a new init."""
        logo = "data:image/png;base64," + base64.b64encode(png()).decode()
        html = ("<style>.hidden{display:none}</style><p class=hidden>UNSTYLED</p>"
                f"<p id=text>NOSCRIPT</p><img src='{logo}'><script>"
                "document.getElementById('text').innerHTML='SCRIPT'</script>").encode()
        run(sys.executable, "-c", RESTART,
            os.environ.get("WK_TEST_LIBRARY", "libwkhtmltox.so"), self.dir, data=html)
        first = (self.dir / "0.png").read_bytes()
        self.assertTrue(first.startswith(b"\x89PNG"))
        for cycle in range(3):
            with self.subTest(cycle=cycle):
                report = self.dir / f"{cycle}.pdf"
                text = run("pdftotext", report, "-").stdout.decode()
                self.assertEqual(text.split(), ["SCRIPT"])
                self.assertIn(b"/Subtype /Image", report.read_bytes())
                self.assertEqual((self.dir / f"{cycle}.png").read_bytes(), first)

    def test_missing_web_font(self):
        # Print layout requests the font again after the page network manager is disposed.
        source = self.dir / "font.html"
        source.write_text("<style>@font-face{font-family:Missing;src:url(missing.ttf)}"
                          "p{font-family:Missing}</style><p>BODY</p>")
        result = run("wkhtmltopdf", "--enable-local-file-access", source, self.pdf, status=1)
        self.assertIn(b"ContentNotFoundError", result.stderr)

    def test_smart_width(self):
        self.settings("wkhtmltoimage", "global", b"smartWidth", b"false")

    def test_media_alias(self):
        self.settings("wkhtmltopdf", "object", b"web.printMediaType", b"true",
                      b"load.printMediaType")


if __name__ == "__main__":
    unittest.main(verbosity=2)
