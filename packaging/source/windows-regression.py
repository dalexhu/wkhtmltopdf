"""Run selected regressions on Windows with PyMuPDF instead of Poppler."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

import pymupdf

import regression

native_run = regression.run


def run(*args, **kwargs):
    if args[0] != "pdftotext":
        return native_run(*args, **kwargs)
    with pymupdf.open(args[-2]) as doc:
        if "-bbox" in args:
            text = "".join("<page >" + "".join(
                f'<word xMin="{x0}" yMin="{y0}" xMax="{x1}" yMax="{y1}">{word}</word>\n'
                for x0, y0, x1, y1, word, *_ in page.get_text("words")) for page in doc)
        else:
            # Like pdftotext, end every page with a form feed.
            text = "".join(page.get_text() + "\f" for page in doc)
    return subprocess.CompletedProcess(args, 0, text.encode())


if __name__ == "__main__":
    bindir = Path(sys.argv[1]).resolve()
    os.environ["PATH"] = str(bindir) + os.pathsep + os.environ["PATH"]
    os.environ.setdefault("WK_TEST_LIBRARY", str(bindir / "wkhtmltox.dll"))
    regression.run = run
    suite = unittest.TestSuite(map(regression.Regression, (
        "test_library_restart",
        "test_nested_table_keeps_last_row",
        "test_nested_table_in_shared_row_keeps_last_row",
        "test_overflowing_image_stays_in_row",
        "test_moved_row_drops_unused_space",
        "test_unicode_option_paths",
        "test_unicode_option_text",
        "test_unicode_batch_options",
        "test_unicode_image_options",
    )))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
