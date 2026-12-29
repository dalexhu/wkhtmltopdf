"""Native Windows smoke tests of a freshly unpacked source build."""
import _ctypes
import ctypes
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, timeout=45).stdout


root = Path(sys.argv[1]).resolve()
version = Path("VERSION").read_text().strip()
pdf = root / "bin/wkhtmltopdf.exe"
image = root / "bin/wkhtmltoimage.exe"
dll = root / "bin/wkhtmltox.dll"
for path in (pdf, image, dll):
    with path.open("rb") as f:
        f.seek(0x3c)
        f.seek(int.from_bytes(f.read(4), "little"))
        if f.read(6) != b"PE\0\0\x64\x86":
            raise RuntimeError(f"Expected an AMD64 PE file: {path}")
for tool in (pdf, image):
    output = run(tool, "--version").decode().strip()
    print(output)
    if not output.endswith(f" {version} (with patched qt)"):
        raise RuntimeError(output)
lib = ctypes.WinDLL(str(dll))
lib.wkhtmltopdf_version.restype = ctypes.c_char_p
if lib.wkhtmltopdf_version().decode() != version or not lib.wkhtmltopdf_extended_qt():
    raise RuntimeError("Unexpected DLL version or missing patched Qt")
for export in Path("src/lib/lib.def").read_text().splitlines():
    if export.startswith("wkhtml"):
        getattr(lib, export.strip())

for api, kind, key in (("wkhtmltopdf", "object", b"load.mediaLoadErrorHandling"),
                       ("wkhtmltoimage", "global", b"loadPage.mediaLoadErrorHandling")):
    create = getattr(lib, f"{api}_create_{kind}_settings")
    create.restype = ctypes.c_void_p
    obj = ctypes.c_void_p(create())
    if not obj:
        raise RuntimeError(f"{api} could not allocate settings")
    try:
        setter = getattr(lib, f"{api}_set_{kind}_setting")
        getter = getattr(lib, f"{api}_get_{kind}_setting")
        buf = ctypes.create_string_buffer(16)
        if (not setter(obj, key, b"abort") or not getter(obj, key, buf, len(buf))
                or buf.value != b"abort"):
            raise RuntimeError(f"{api} media policy did not round-trip")
    finally:
        getattr(lib, f"{api}_destroy_{kind}_settings")(obj)

# The Qt application outlives shutdown, so its window procedures must stay loaded.
if not lib.wkhtmltopdf_init(0) or not lib.wkhtmltopdf_deinit():
    raise RuntimeError("Library start-up or shutdown failed")
_ctypes.FreeLibrary(lib._handle)
module = ctypes.WinDLL("kernel32").GetModuleHandleW
module.argtypes, module.restype = [ctypes.c_wchar_p], ctypes.c_void_p
if not module(str(dll)):
    raise RuntimeError("The DLL was unloaded while its Qt application exists")


def page_count(report):
    data = report.read_bytes()
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise RuntimeError("Invalid PDF")
    return len(re.findall(rb"/Type\s*/Page\b", data))


with tempfile.TemporaryDirectory() as tmp:
    report = Path(tmp) / "multi page.pdf"
    png = Path(tmp) / "report.png"
    run(pdf, "-q", "--header-center", "Report", "--footer-center", "[page]/[topage]",
        "docker/tests/basic.html", "docker/tests/second.html", report)
    if page_count(report) != 2:
        raise RuntimeError("Expected a two-page PDF")
    table = Path(tmp) / "table.html"
    table.write_text('<table><tr><td>A</td></tr><tr style="page-break-before:always">'
                     '<td rowspan="3">B</td></tr></table>', encoding="ascii")
    run(pdf, "-q", table, report)
    if page_count(report) != 2:
        raise RuntimeError("Expected a page break before the spanning row")
    run(image, "-q", "docker/tests/basic.html", png)
    if not png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Expected a PNG")
