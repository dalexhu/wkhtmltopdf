"""Compare Linux wkhtmltopdf binaries without modifying the checkout or using the network."""
import argparse
import hashlib
import os
import random
import re
import resource
import statistics
import struct
import subprocess
import tempfile
import time
import zlib
from pathlib import Path


def convert(binary, folder, html, delay=0, *options):
    src = folder / "input.html"
    pdf = folder / "out.pdf"
    src.write_text(html)
    pdf.unlink(missing_ok=True)
    cmd = [binary, "-q", "--javascript-delay", str(delay), *options, src, pdf]
    start = time.monotonic()
    with subprocess.Popen(cmd) as proc:
        # wait4 returns CPU time and peak RSS for this conversion alone.
        while True:
            pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
            if pid:
                proc.returncode = os.waitstatus_to_exitcode(status)
                break
            if time.monotonic() - start > 20:
                proc.kill()
                raise TimeoutError(cmd)
            time.sleep(0.005)
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return pdf, time.monotonic() - start, usage.ru_utime + usage.ru_stime, usage.ru_maxrss


def event_loop(binary, folder):
    runs = [convert(binary, folder, "<p>Ready</p>", 200) for _ in range(20)]
    print("20 conversions, 200 ms delay: median wall/CPU seconds",
          *(round(statistics.median(r[i] for r in runs), 3) for i in (1, 2)))


def tables(binary, folder):
    def pages(row, rule, span):
        html = "<style>body{margin:0}table{border-collapse:collapse}td{height:40px}</style><table>"
        for i in range(1, 22):
            style = f"page-break-before:{rule}" if i == row else ""
            extra = ' rowspan="3"' if span and i == 21 else ""
            html += f'<tr style="{style}"><td{extra}>R{i:02}</td></tr>'
        pdf = convert(binary, folder, html + "</table>", 0, "--page-height", "100mm",
                      "--page-width", "90mm")[0]
        text = subprocess.check_output(["pdftotext", pdf, "-"]).decode()
        return [re.findall(r"R[0-9]+", p) for p in text.split("\f") if p.strip()]

    normal = pages(0, "auto", False)
    boundary = int(normal[1][0][1:])
    for row, rule, span in [(0, "auto", False), (4, "always", False),
                            (boundary, "avoid", False), (0, "auto", True)]:
        try:
            result = pages(row, rule, span)
            print(rule, row, "rowspan" if span else "", [p[0] for p in result],
                  "intact", sum(result, []) == [f"R{i:02}" for i in range(1, 22)])
        except subprocess.CalledProcessError as exc:
            print(rule, row, "rowspan" if span else "", "exit", exc.returncode)


def images(binary, folder):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    w, h = 2560, 1800
    for noisy in (False, True):
        rng = random.Random(3707)
        data = b"".join(b"\0" + (rng.randbytes(w * 3) if noisy else b"\x20\x60\x90" * w)
                        for _ in range(h))
        (folder / "test.png").write_bytes(
            b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(data)) + chunk(b"IEND", b""))
        runs = [convert(binary, folder, '<img width="700" src="test.png">', 0,
                        "--allow", folder, "--image-dpi", "600") for _ in range(3)]
        pdf = runs[-1][0]
        pixels = subprocess.check_output(["pdftoppm", "-r", "72", pdf])
        print("noise" if noisy else "solid", "PDF bytes", pdf.stat().st_size,
              "median CPU seconds / peak KiB", *(round(statistics.median(r[i] for r in runs), 3)
                                                 for i in (2, 3)),
              "raster", hashlib.sha256(pixels).hexdigest()[:16])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    probes = {"event_loop": event_loop, "tables": tables, "images": images}
    parser.add_argument("probe", choices=probes)
    parser.add_argument("binaries", nargs="+")
    args = parser.parse_args()
    for path in args.binaries:
        print(path, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            probes[args.probe](path, Path(tmp))
