"""Run the nested table regressions on Windows with PyMuPDF instead of Poppler."""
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
        text = "\f".join(page.get_text() for page in doc)
    return subprocess.CompletedProcess(args, 0, text.encode())


if __name__ == "__main__":
    os.environ["PATH"] = str(Path(sys.argv[1]).resolve()) + os.pathsep + os.environ["PATH"]
    regression.run = run
    suite = unittest.TestSuite(map(regression.Regression, (
        "test_nested_table_keeps_last_row",
        "test_nested_table_in_shared_row_keeps_last_row",
    )))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
