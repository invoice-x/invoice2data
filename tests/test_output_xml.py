"""XML output renders str/number/date/list value types (output/to_xml.py)."""

import datetime
from pathlib import Path
from typing import IO
from typing import Any
from xml.etree import ElementTree
from xml.parsers.expat import ExpatError

import pytest

from invoice2data.output import to_xml


def test_xml_format_error_preserves_previous_report(tmp_path: Path) -> None:
    """A bad field in the second invoice must leave the last report readable."""
    target = tmp_path / "report.xml"
    first = {"invoice_number": "OLD001"}
    to_xml.write_to_file([first], str(target))
    previous = target.read_bytes()
    assert b"<invoice_number>OLD001</invoice_number>" in previous

    with pytest.raises(ExpatError):
        to_xml.write_to_file([first, {"PO number": "K12"}], str(target))
    assert target.read_bytes() == previous

    to_xml.write_to_file([{"invoice_number": "NEW002"}], str(target))
    assert b"<invoice_number>NEW002</invoice_number>" in target.read_bytes()


def test_xml_format_error_does_not_create_report(tmp_path: Path) -> None:
    """A failed first export must leave the suffixed destination absent."""
    with pytest.raises(ExpatError):
        to_xml.write_to_file([{"PO number": "K12"}], str(tmp_path / "report"))
    assert not (tmp_path / "report.xml").exists()


def test_xml_is_utf8_with_a_non_utf8_locale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The report has no encoding declaration, so it has to be UTF-8."""
    original_open = Path.open

    def cp1252_open(
        path: Path,
        mode: str = "r",
        buffering: int = -1,
        encoding: str | None = None,
        errors: str | None = None,
        newline: str | None = None,
    ) -> IO[Any]:
        if "b" not in mode and encoding in (None, "locale"):
            encoding = "cp1252"  # the default on western European Windows
        return original_open(path, mode, buffering, encoding, errors, newline)

    monkeypatch.setattr(Path, "open", cp1252_open)
    target = tmp_path / "out.xml"
    to_xml.write_to_file([{"issuer": "Müller", "city": "Łódź"}], str(target))

    item = ElementTree.parse(target).find("item")  # noqa: S314
    assert item is not None
    assert item.findtext("issuer") == "Müller"
    assert item.findtext("city") == "Łódź"


def test_xml_handles_all_value_types(tmp_path: Path) -> None:
    data = [
        {
            "issuer": "ACME",  # str
            "amount": 100.0,  # float
            "count": 3,  # int
            "date": datetime.datetime(2024, 1, 1),  # date
            "lines": [{"name": "Widget", "qty": 2}],  # list of dicts
        }
    ]
    target = tmp_path / "out.xml"
    to_xml.write_to_file(data, str(target))

    text = target.read_text(encoding="utf-8")
    assert "<issuer>ACME</issuer>" in text
    assert "<amount>100.0</amount>" in text
    assert "<count>3</count>" in text
    assert "2024-01-01" in text  # date formatted
    assert "<item>" in text  # list element rendered as <item>
    assert "<name>Widget</name>" in text


def test_xml_handles_scalar_lists(tmp_path: Path) -> None:
    """Regression: a list of floats / strings / dates used to blow up.

    `AttributeError: 'float' object has no attribute 'items'` because the
    list branch recursed into dict_to_tags() unconditionally.
    """
    data = [
        {
            "amounts": [12.5, 99.0, 0.0],  # list of floats
            "tags": ["alpha", "beta"],  # list of strings
            "dates": [
                datetime.datetime(2024, 1, 1),
                datetime.datetime(2024, 6, 30),
            ],
        }
    ]
    target = tmp_path / "scalars.xml"
    to_xml.write_to_file(data, str(target))

    text = target.read_text(encoding="utf-8")
    assert "<item>12.5</item>" in text
    assert "<item>99.0</item>" in text
    assert "<item>alpha</item>" in text
    assert "<item>beta</item>" in text
    assert "<item>2024-01-01</item>" in text
    assert "<item>2024-06-30</item>" in text
