"""Issue #758 -- ``type: iban`` normalises and mod-97-validates IBAN fields."""

import logging

import pytest

from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.extract.loader import read_templates
from invoice2data.extract.parsers import regex as regex_parser


_TEMPLATE_STUB = InvoiceTemplate(
    [
        ("issuer", "test"),
        ("keywords", ["test"]),
        ("exclude_keywords", []),
        ("template_name", "test.yml"),
        (
            "options",
            {
                "currency": "EUR",
                "languages": [],
                "decimal_separator": ".",
                "remove_whitespace": False,
                "remove_accents": False,
                "lowercase": False,
                "date_formats": [],
                "replace": [],
            },
        ),
    ]
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("GB82 WEST 1234 5698 7654 32", "GB82WEST12345698765432"),
        ("NL91-ABNA-0417-1643-00", "NL91ABNA0417164300"),
        ("nl91 abna 0417 1643 00", "NL91ABNA0417164300"),
        ("DE89370400440532013000", "DE89370400440532013000"),
    ],
)
def test_coerce_iban_normalises_valid(value: str, expected: str) -> None:
    assert _TEMPLATE_STUB.coerce_type(value, "iban") == expected


@pytest.mark.parametrize(
    "value",
    [
        "GB82 WEST 1234 5698 7654 33",  # checksum fails
        "AT97 2011 1845 5353 130",  # one character short (the #758 case)
        "NL91 ABNA",  # too short to be an IBAN
    ],
)
def test_coerce_iban_drops_invalid(
    value: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        assert _TEMPLATE_STUB.coerce_type(value, "iban") is None
    assert "Dropping invalid IBAN" in caplog.text


def test_regex_parser_keeps_only_valid_iban() -> None:
    settings = {"regex": r"IBAN:\s+([A-Z0-9 ]+?)\n", "type": "iban"}
    content = "IBAN: GB82 WEST 1234 5698 7654 33\nIBAN: NL91 ABNA 0417 1643 00\n"
    result = regex_parser.parse(_TEMPLATE_STUB, "iban", settings, content)
    assert result == "NL91ABNA0417164300"


def test_regex_parser_returns_nothing_when_all_invalid() -> None:
    settings = {"regex": r"IBAN:\s+([A-Z0-9 ]+?)\n", "type": "iban"}
    content = "IBAN: GB82 WEST 1234 5698 7654 33\n"
    assert not regex_parser.parse(_TEMPLATE_STUB, "iban", settings, content)


@pytest.fixture(scope="module")
def anwb_template() -> InvoiceTemplate:
    return next(t for t in read_templates() if t["template_name"] == "nl.anwb.yml")


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("IBAN NL91ABNA0417164300\nBIC ABNANL2A\n", "NL91ABNA0417164300"),
        ("IBAN NL91 ABNA 0417 1643 00\nBIC ABNANL2A\n", "NL91ABNA0417164300"),
        ("IBAN NL91-ABNA-0417-1643-00\r\nBIC ABNANL2A\r\n", "NL91ABNA0417164300"),
        ("IBAN AT97 2011 1845 5353 1300\nBIC ABNANL2A\n", "AT972011184553531300"),
    ],
)
def test_anwb_template_extracts_full_iban(
    anwb_template: InvoiceTemplate, content: str, expected: str
) -> None:
    settings = anwb_template["fields"]["iban"]
    assert regex_parser.parse(anwb_template, "iban", settings, content) == expected
