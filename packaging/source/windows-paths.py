"""Exercise input and output paths separately, without enabling local file access."""
from pathlib import Path
import subprocess
import sys
import tempfile


def check(root):
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name, suffix, magic in [("wkhtmltopdf", ".pdf", b"%PDF-"),
                                    ("wkhtmltoimage", ".png", b"\x89PNG")]:
            for mode in ("ascii", "input", "output", "both"):
                src = base / ("中文 输入.html" if mode in ("input", "both") else "source file.html")
                dest = base / ("输出 目录" if mode in ("output", "both") else "out")
                dest.mkdir(exist_ok=True)
                target = dest / ((mode + " 报表" if dest.name != "out" else mode) + suffix)
                src.write_text('<meta charset="utf-8"><p>中文报告</p>', encoding="utf-8")
                proc = subprocess.run([root / (name + ".exe"), "-q", src, target],
                                      capture_output=True, timeout=45)
                ok = proc.returncode == 0 and target.exists() and target.read_bytes().startswith(magic)
                print(name, mode, "PASS" if ok else "FAIL", proc.returncode, repr(proc.stderr[-180:]))
                if not ok:
                    failures.append((name, mode))
    if failures:
        raise RuntimeError(f"Path failures: {failures}")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
