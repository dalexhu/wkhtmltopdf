"""Run against the experimental Mac binaries with PyMuPDF installed."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

import pymupdf


def check_web_fonts(bindir, root):
    """Load two faces of a family that is not installed on this Mac."""
    fonts = Path("/System/Library/Fonts/Supplemental")
    for name, target in (("Georgia.ttf", "regular.ttf"), ("Georgia Bold.ttf", "bold.ttf")):
        data = (fonts / name).read_bytes()
        # Names of equal length keep every table offset valid.
        for encoding in ("ascii", "utf-16-be"):
            data = data.replace("Georgia".encode(encoding), "WkProbe".encode(encoding))
        (root / target).write_bytes(data)
    source, report = root / "fonts.html", root / "fonts.pdf"
    source.write_text("""<meta charset="utf-8"><style>
        @font-face{font-family:Probe;src:url(regular.ttf)}
        @font-face{font-family:Probe;font-weight:bold;src:url(bold.ttf)}
        p{font-family:Probe,Courier}</style><p>Regular</p><p><b>Bold</b></p>""", encoding="utf-8")
    subprocess.run([bindir / "wkhtmltopdf", "-q", "--enable-local-file-access",
                    source, source, report], check=True, timeout=15)
    with pymupdf.open(report) as doc:
        for page in doc:
            used = {span["text"].strip(): span["font"]
                    for block in page.get_text("dict")["blocks"]
                    for line in block.get("lines", []) for span in line["spans"]}
            if used != {"Regular": "WkProbe", "Bold": "WkProbe-Bold"}:
                raise ValueError(f"Web fonts not used on page {page.number+1}: {used}")


PRINTER_PROBE = """
#include <ApplicationServices/ApplicationServices.h>
#include <unistd.h>
static void used(void) { write(2, "printer queried\\n", 16); _exit(86); }
static OSStatus list(PMServer s, CFArrayRef *a) { used(); return PMServerCreatePrinterList(s, a); }
static OSStatus current(PMPrintSession s, PMPrinter *p) { used(); return PMSessionGetCurrentPrinter(s, p); }
#define SWAP(new, old) __attribute__((used, section("__DATA,__interpose"))) \\
    static const void *swap_##new[] = {(const void *)new, (const void *)old};
SWAP(list, PMServerCreatePrinterList)
SWAP(current, PMSessionGetCurrentPrinter)
"""


def check_no_printer_query(bindir, root):
    """PrintCore keeps a printer description for every query, so PDF output must make none."""
    code, probe = root / "probe.c", root / "probe.dylib"
    source, report = root / "printer.html", root / "printer.pdf"
    code.write_text(PRINTER_PROBE, encoding="utf-8")
    source.write_text("<p>Printer</p>", encoding="utf-8")
    subprocess.run(["cc", "-dynamiclib", "-w", code, "-framework", "ApplicationServices",
                    "-o", probe], check=True, timeout=60)
    result = subprocess.run([bindir / "wkhtmltopdf", "-q", source, report], timeout=15,
                            env={**os.environ, "DYLD_INSERT_LIBRARIES": str(probe)},
                            stderr=subprocess.PIPE)
    if result.returncode or not report.is_file():
        raise ValueError(f"PDF output failed: {result.returncode} {result.stderr!r}")


def smoke(bindir):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "sample.html"
        report = root / "report.pdf"
        image = root / "image.png"
        source.write_text("""<meta charset="utf-8"><style>body{font-family:'PingFang SC'}</style>
            <h1>中文标题</h1><p>大坝安全监测报告 水位 米</p><a href="#末尾">查看末尾</a>
            <h2 id="末尾" style="page-break-before:always">末尾</h2>""", encoding="utf-8")
        subprocess.run([bindir / "wkhtmltopdf", "-q", "toc", source, report],
                       check=True, timeout=15)
        with pymupdf.open(report) as doc:
            text = ["".join(page.get_text().split()) for page in doc]
            if (len(text) != 3 or "中文标题末尾" not in text[0]
                    or "中文标题大坝安全监测报告水位米" not in text[1] or "末尾" not in text[2]):
                raise ValueError(text)
            for index, expected in [(0, {1, 2}), (1, {2})]:
                if not expected.issubset(link.get("page") for link in doc[index].get_links()):
                    raise ValueError(f"Missing internal destination on page {index+1}")
        # A missing CoreText font list silently substitutes Helvetica for every
        # family. Check the actual PDF font and script-generated content.
        source.write_text("""<meta charset="utf-8"><style>body{font-family:Courier}</style>
            <p id="data">unprocessed</p>
            <script>document.getElementById('data').textContent='Rendered 123';</script>""",
                          encoding="utf-8")
        subprocess.run([bindir / "wkhtmltopdf", "-q", source, report],
                       check=True, timeout=15)
        with pymupdf.open(report) as doc:
            if len(doc) != 1 or "".join(doc[0].get_text().split()) != "Rendered123":
                raise ValueError("Script did not update the report")
            if not any("Courier" in font[3] for font in doc[0].get_fonts()):
                raise ValueError("CSS font selection failed")
        check_web_fonts(bindir, root)
        check_no_printer_query(bindir, root)
        subprocess.run([bindir / "wkhtmltoimage", "-q", source, image],
                       check=True, timeout=15)
        with pymupdf.open(image) as doc:
            if min(doc[0].get_pixmap(colorspace=pymupdf.csGRAY).samples) >= 240:
                raise ValueError("Blank image")


if __name__ == "__main__":
    smoke(Path(sys.argv[1]).resolve())
