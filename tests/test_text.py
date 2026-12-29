"""Tests for the plain-text input backend."""

import locale
from pathlib import Path

import pytest

from invoice2data.input import text


pytestmark = pytest.mark.windows_strict

CONTENT = "ČÍSLO ZÁKAZNÍKA: 0134567813\nDatum vystavení: 11.11.2023\n"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_reads_utf8(tmp_path: Path, encoding: str) -> None:
    invoice = tmp_path / "invoice.txt"
    invoice.write_text(CONTENT, encoding=encoding)

    assert text.to_text(str(invoice)) == CONTENT


def test_falls_back_to_the_locale_encoding(tmp_path: Path) -> None:
    encoding = locale.getpreferredencoding(False)
    invoice = tmp_path / "invoice.txt"
    invoice.write_bytes("Müller café 12,50\n".encode(encoding))

    assert text.to_text(str(invoice)) == "Müller café 12,50\n"
