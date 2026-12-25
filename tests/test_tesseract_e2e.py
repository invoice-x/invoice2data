r"""End-to-end OCR test: scanned image -> real tesseract -> template -> data.

``tests/files/scanned-invoice.png`` is a fictional invoice made with ImageMagick
and the free DejaVu Sans font. To regenerate it::

    convert -size 900x640 xc:white -font DejaVu-Sans -pointsize 28 -fill black \
        -annotate +40+60 'Zorvex Example Supplies\n1 Sample Street, 00000 Testville' \
        -annotate +40+190 'Invoice number: 2026-0417\nInvoice date: 2026-03-14' \
        -annotate +40+320 'Description              Amount\nPaper samples            124.00\nVAT 20%                   24.80' \
        -annotate +40+490 'Total due: EUR 148.80' \
        -rotate 0.4 -colorspace Gray -threshold 60% -strip \
        -density 150 -units PixelsPerInch -depth 1 tests/files/scanned-invoice.png
"""

import datetime
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

from invoice2data import extract_data
from invoice2data.extract.loader import read_templates
from invoice2data.input import tesseract


@pytest.mark.skipif(
    sys.platform == "win32"
    or not tesseract.is_available()
    or not shutil.which("pdftotext"),
    reason="requires a non-Windows system with tesseract, ImageMagick and pdftotext",
)
def test_scanned_invoice_to_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The backend writes to the temp dir; isolate it so no stale output is read.
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("OMP_THREAD_LIMIT", "1")

    result = extract_data(
        "tests/files/scanned-invoice.png",
        read_templates("tests/custom/templates"),
        tesseract,
    )

    # Only the fields the template reads: the rest of the OCR text may vary.
    assert result["issuer"] == "Zorvex Example Supplies"
    assert result["invoice_number"] == "2026-0417"
    assert result["date"] == datetime.datetime(2026, 3, 14)
    assert result["amount"] == 148.80
    assert result["currency"] == "EUR"
