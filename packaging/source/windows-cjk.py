"""Check text and embedded glyphs in a native Windows PDF, including its TOC."""
import ctypes
from pathlib import Path
import subprocess
import sys
import tempfile

import pymupdf


def check(binary, directory, family, names):
    title = "中文标题"
    body = "大坝安全监测报告 水位 米 温度 变化趋势"
    source = directory / "report input.html"
    report = directory / "report output.pdf"
    source.write_text(f"""<!doctype html><meta charset="utf-8">
        <style>body {{font-family:'{family}';}}</style>
        <h1>{title}</h1><p>{body}</p>""", encoding="utf-8")
    subprocess.run([binary, "toc", source, report], check=True, timeout=60)
    with pymupdf.open(report) as doc:
        if len(doc) != 2:
            raise ValueError(f"Expected TOC and body, got {len(doc)} pages")
        for page, expected in zip(doc, (title, title + body)):
            text = "".join(page.get_text().split())
            fonts = page.get_fonts()
            print(f"{family} page {page.number+1}: {ascii(text)}, fonts={ascii(fonts)}", flush=True)
            if "".join(expected.split()) not in text:
                raise ValueError("Incorrect Chinese text")
            if page.number == 1 and not any(
                any(name.casefold() in font[3].casefold() for name in names) and doc.extract_font(font[0])[3]
                for font in fonts
            ):
                raise ValueError(f"Missing embedded {family}")
            for span in page.get_texttrace():
                for code, glyph, _, rect in span["chars"]:
                    if chr(code) in expected and chr(code) != " ":
                        pix = page.get_pixmap(clip=rect, colorspace=pymupdf.csGRAY)
                        if glyph <= 0 or not pix.samples or min(pix.samples) >= 240:
                            raise ValueError(f"Missing glyph U+{code:04X}")


if __name__ == "__main__":
    import os
    binary = Path(sys.argv[1]).resolve()
    font = str(Path(sys.argv[2]).resolve())
    gdi = ctypes.windll.gdi32
    if not gdi.AddFontResourceW(font):
        raise ctypes.WinError()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            check(binary, Path(tmp), "Noto Sans CJK SC", ["NotoSansCJKSC"])
            for filename, family, names in [
                ("msyh.ttc", "Microsoft YaHei", ["MicrosoftYaHei", "Microsoft YaHei"]),
                ("simsun.ttc", "SimSun", ["SimSun"]),
            ]:
                if (Path(os.environ["WINDIR"]) / "Fonts" / filename).exists():
                    check(binary, Path(tmp), family, names)
                else:
                    print(f"SKIP {family} (not installed)")
    finally:
        gdi.RemoveFontResourceW(font)
