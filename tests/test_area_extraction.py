"""Verification harness for area (region) extraction.

There were no goldens for area extraction, which blocks safely reworking it (the
"parse once + crop in Python" optimization, #2). These tests lock the current
``pdftotext`` area behavior as the contract any future implementation must keep:
an ``area`` returns ONLY the text inside the requested rectangle. When #2 lands,
add parallel assertions that the Python-crop output satisfies the same checks.
"""

import shutil
from typing import Any

import pytest

from invoice2data.input import pdftotext


pytestmark = pytest.mark.skipif(
    shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed"
)

OYO = "tests/compare/oyo.pdf"
# Top band of page 1 (A4 at r=100 dpi ~ 827x1169 px): just the header region.
TOP_BAND = {"f": 1, "l": 1, "r": 100, "x": 0, "y": 0, "W": 900, "H": 120}


def test_area_returns_only_the_requested_region() -> None:
    full = pdftotext.to_text(OYO)
    top = pdftotext.to_text(OYO, TOP_BAND)

    assert "PAYMENT RECEIPT" in top  # header is inside the band
    assert "Date: 31/12/2017" in top
    assert len(top) < len(full)  # genuinely a smaller region than the full page


def test_area_excludes_content_outside_the_region() -> None:
    full = pdftotext.to_text(OYO)
    top = pdftotext.to_text(OYO, TOP_BAND)

    assert "OYO" in full  # present lower on the page
    assert "OYO" not in top  # but excluded by the top-band crop


def test_area_crop_text_is_field_regex_matchable() -> None:
    # End-to-end: the cropped region text feeds a field regex (as in a template).
    from invoice2data.extract.parsers import regex
    from invoice2data.input import extract_text

    text = extract_text(pdftotext, OYO, TOP_BAND)
    value = regex.parse(None, "date", {"regex": r"Date:\s*(\S+)"}, text)
    assert value == "31/12/2017"


def test_pdfium_area_extraction() -> None:
    # pypdfium2 supports the same area crop in-process (coordinate-flipped).
    import pytest

    pytest.importorskip("pypdfium2")
    from invoice2data.input import pdfium

    assert pdfium.SUPPORTS_AREA is True
    top = pdfium.to_text(OYO, TOP_BAND)
    assert "PAYMENT RECEIPT" in top  # header inside the band
    assert "31/12/2017" in top
    assert "OYO" not in top  # excluded by the top-band crop


def test_pdftotext_missing_area_key_raises_template_syntax_error() -> None:
    """Bad area block used to `AssertionError`; now raises `TemplateSyntaxError`."""
    from invoice2data.exceptions import TemplateSyntaxError

    incomplete_area = {"f": 1, "l": 1, "r": 300}  # missing x, y, W, H
    with pytest.raises(TemplateSyntaxError, match="missing required key"):
        pdftotext.to_text(OYO, incomplete_area)


def test_pdfium_missing_area_key_raises_template_syntax_error() -> None:
    """Bad area block used to `AssertionError`; now raises `TemplateSyntaxError`."""
    pytest.importorskip("pypdfium2")
    from invoice2data.exceptions import TemplateSyntaxError
    from invoice2data.input import pdfium

    incomplete_area = {"f": 1, "l": 1, "r": 300}  # missing x, y, W, H
    with pytest.raises(TemplateSyntaxError, match="missing required key"):
        pdfium.to_text(OYO, incomplete_area)


def test_area_text_is_utf8_with_a_non_utf8_locale(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Area words are read as UTF-8, like the full page, whatever the locale."""
    import subprocess

    original_run = subprocess.run

    def cp1252_run(*args: Any, **kwargs: Any) -> Any:
        if kwargs.get("text") and not kwargs.get("encoding"):
            kwargs["encoding"] = "cp1252"  # the default on western European Windows
        return original_run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", cp1252_run)
    page = {"f": 1, "l": 1, "r": 100, "x": 0, "y": 0, "W": 900, "H": 1200}
    pdftotext._words.cache_clear()
    try:
        text = pdftotext.to_text("tests/compare/NetpresseInvoice.pdf", page)
    finally:
        pdftotext._words.cache_clear()

    assert "Désignation" in text
    assert "€" in text
