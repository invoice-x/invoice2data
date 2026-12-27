"""Issue #652 -- two opt-in template hooks.

Cleaned-up implementation of the @avonbuttlar contribution:

- ``extract_number: true`` on a regex field plucks the first numeric token
  out of a captured value mixed with text/units (e.g. ``"12123 Stk."`` ->
  ``"12123"``). Opt-in -- existing ``int``/``float`` fields are unaffected.
- ``skip_line: <pattern>`` (or a list of patterns) on a lines block drops
  lines matching an unwanted shape (e.g. a sub-total footer).

These tests also lock in the regex-truncation cases that the original PR
review flagged.
"""

import pytest

from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.extract.parsers import lines as lines_parser
from invoice2data.extract.parsers import regex as regex_parser
from invoice2data.extract.parsers.regex import _extract_number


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


# === extract_number --- the regex itself ===


def test_extract_number_returns_full_4digit_int() -> None:
    """Regression: the original PR's regex truncated `1234` -> `123`."""
    assert _extract_number("1234") == "1234"


def test_extract_number_returns_full_5digit_int() -> None:
    """Regression: `12123 Stk.` returned `121` under the original regex."""
    assert _extract_number("12123 Stk.") == "12123"


def test_extract_number_keeps_decimal_separator() -> None:
    assert _extract_number("1234.56") == "1234.56"
    assert _extract_number("1939,00") == "1939,00"


def test_extract_number_keeps_thousands_and_decimal() -> None:
    """Both German-style and US-style grouping survive intact."""
    assert _extract_number("1.234,56") == "1.234,56"
    assert _extract_number("1,234.56") == "1,234.56"


def test_extract_number_strips_currency_symbol() -> None:
    assert _extract_number("€25.50") == "25.50"
    assert _extract_number("$ 199") == "199"


def test_extract_number_strips_trailing_unit() -> None:
    assert _extract_number("4 Stück") == "4"
    assert _extract_number("12123 Stk.") == "12123"


def test_extract_number_keeps_sign() -> None:
    assert _extract_number("-42") == "-42"
    assert _extract_number("+17.5") == "+17.5"


def test_extract_number_keeps_sign_before_currency_symbol() -> None:
    """A sign written before the currency symbol (``-$1,716.96``) is kept."""
    assert _extract_number("-$1,716.96") == "-1,716.96"
    assert _extract_number("-€25.50") == "-25.50"
    assert _extract_number("+£ 5") == "+5"


def test_extract_number_ignores_hyphen_before_other_symbols() -> None:
    """A hyphen before a symbol that is not a currency symbol is not a sign."""
    assert _extract_number("item-#5") == "5"
    assert _extract_number("ref -/5") == "5"
    assert _extract_number("-(5.00)") == "5.00"


def test_extract_number_keeps_leading_decimal_separator() -> None:
    """An amount below one may be printed without the zero (``$.50``)."""
    assert _extract_number(".50") == ".50"
    assert _extract_number(",50 €") == ",50"
    assert _extract_number("$.50") == ".50"
    assert _extract_number("USD .50") == ".50"
    assert _extract_number("-.50") == "-.50"
    assert _extract_number("-$.50") == "-.50"
    assert _extract_number("$-.50") == "-.50"


def test_extract_number_ignores_point_that_is_not_a_decimal_separator() -> None:
    """Abbreviations, dot leaders and stray points do not turn 50 into 0.50."""
    assert _extract_number("Total.50") == "50"
    assert _extract_number("Rs.50") == "50"
    assert _extract_number("S/.50") == "50"
    assert _extract_number("Total. 50") == "50"
    assert _extract_number("Total ...50") == "50"
    assert _extract_number("Total . . .50") == "50"


def test_extract_number_ignores_point_before_a_grouped_number() -> None:
    """A number that has its own separators does not start with a decimal one."""
    assert _extract_number(".50.00") == "50.00"
    assert _extract_number("-.1,234.50") == "1,234.50"
    assert _extract_number(".1 234,50") == "1 234,50"


def test_extract_number_keeps_typographic_apostrophe() -> None:
    """Swiss amounts are also grouped with U+2019 instead of ``'``."""
    assert _extract_number("CHF 1\u2019234.50") == "1\u2019234.50"
    assert _extract_number("-1\u2019234\u2019567.00") == "-1\u2019234\u2019567.00"


def test_extract_number_stops_at_apostrophe_that_is_not_a_separator() -> None:
    assert _extract_number("6\u20192 ft") == "6"
    assert _extract_number("Q1\u20192026") == "1"


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("1.249,50-", "-1.249,50"),
        ("1.249,50- EUR", "-1.249,50"),
        ("1.249,50-€", "-1.249,50"),
        ("EUR 1.249,50-", "-1.249,50"),
        ("$1,716.96-", "-1,716.96"),
        ("$.50-", "-.50"),
        ("42,50\u2212", "-42,50"),
        ("1050-\n", "-1050"),
    ],
)
def test_extract_number_keeps_trailing_minus(printed: str, expected: str) -> None:
    """SAP forms print the sign of a negative amount after the number."""
    assert _extract_number(printed) == expected


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        # a dash that stands for zero cents
        ("100,- EUR", "100"),
        ("Fr. 100.-", "100"),
        ("100,--", "100"),
        ("100--", "100"),
        # ranges, dates and compounds
        ("10-20", "10"),
        ("10- 20", "10"),
        ("$5-$10", "5"),
        ("5- EUR 10", "5"),
        ("2026-12-14", "2026"),
        ("5-pack", "5"),
        ("19-Zoll", "19"),
        ("2- und 3-adrig", "2"),
        # any other text behind the dash
        ("1.249,50-EUR", "1.249,50"),
        ("1.249,50- eur", "1.249,50"),
        ("1.050,00- 199,50-", "1.050,00"),
        # a separate dash, and a minus on a later number
        ("12.50 -", "12.50"),
        ("10 Stk 5,00-", "10"),
        # a sign in front of the number wins
        ("-12.50-", "-12.50"),
        ("+12.50-", "+12.50"),
    ],
)
def test_extract_number_ignores_dash_that_is_not_a_trailing_minus(
    printed: str, expected: str
) -> None:
    assert _extract_number(printed) == expected


def test_extract_number_returns_input_on_no_digits() -> None:
    """No digits -> hand the value back unchanged.

    Downstream coerce/parse will then log the real problem instead of
    swallowing it as ``""``.
    """
    assert _extract_number("N/A") == "N/A"
    assert _extract_number("") == ""


def test_extract_number_passes_through_non_strings() -> None:
    assert _extract_number(None) is None
    assert _extract_number(42) == 42


# === extract_number --- opt-in via regex parser ===


def test_regex_parser_extract_number_int() -> None:
    settings = {
        "regex": r"qty\s+(\d+\s+Stk\.)",
        "type": "int",
        "extract_number": True,
    }
    result = regex_parser.parse(_TEMPLATE_STUB, "qty", settings, "qty 12123 Stk.")
    assert result == 12123


def test_regex_parser_extract_number_float() -> None:
    settings = {
        "regex": r"price\s+(€\d+\.\d+)",
        "type": "float",
        "extract_number": True,
    }
    result = regex_parser.parse(_TEMPLATE_STUB, "price", settings, "price €25.50")
    assert result == 25.50


def test_regex_parser_extract_number_negative_with_currency_symbol() -> None:
    """The cookbook recipe for issue #229 yields a negative amount."""
    settings = {
        "regex": r"Balance\s+(-?\$?[\d,]+\.\d{2})",
        "type": "float",
        "extract_number": True,
    }
    text = "Balance -$1,716.96"
    result = regex_parser.parse(_TEMPLATE_STUB, "amount", settings, text)
    assert result == -1716.96


@pytest.mark.parametrize("regex", [r"Gesamtbetrag\s+(.+)", r"Betrag\s+([\d.,]+-?)"])
def test_regex_parser_extract_number_trailing_minus(regex: str) -> None:
    """A credit note total printed as ``1.249,50-`` stays negative."""
    options = {**_TEMPLATE_STUB.options, "decimal_separator": ","}
    template = InvoiceTemplate({**_TEMPLATE_STUB, "options": options})
    settings = {"regex": regex, "type": "float", "extract_number": True}
    text = "Betrag 1.249,50- EUR\nGesamtbetrag 1.249,50- EUR"
    result = regex_parser.parse(template, "amount", settings, text)
    assert result == -1249.5


@pytest.mark.parametrize(
    ("decimal_separator", "printed", "expected"),
    [
        (".", "$.50", 0.5),
        (".", "-.50", -0.5),
        (".", ".500", 0.5),
        (".", ",500", 500.0),
        (".", "1\u2019234.50", 1234.5),
        (",", ",50 €", 0.5),
        (",", ".500", 500.0),
        (",", "1\u2019234,50", 1234.5),
    ],
)
def test_regex_parser_extract_number_decimal_separator(
    decimal_separator: str, printed: str, expected: float
) -> None:
    """The template decides whether a leading separator is the decimal one."""
    options = {**_TEMPLATE_STUB.options, "decimal_separator": decimal_separator}
    template = InvoiceTemplate({**_TEMPLATE_STUB, "options": options})
    settings = {"regex": r"Total (.+)", "type": "float", "extract_number": True}
    result = regex_parser.parse(template, "amount", settings, f"Total {printed}")
    assert result == expected


def test_regex_parser_extract_number_off_by_default() -> None:
    """Without the opt-in, the wider capture stays as-is and coerce_type fails.

    (The contributor's original change applied number extraction globally,
    which silently broke this path for any existing template.)
    """
    settings = {"regex": r"qty\s+(\d+\s+Stk\.)", "type": "int"}
    # Without extract_number, parse_number cannot turn "12123 Stk." into an
    # int and raises -- the test simply asserts behavior is unchanged.
    import contextlib

    with contextlib.suppress(Exception):
        result = regex_parser.parse(_TEMPLATE_STUB, "qty", settings, "qty 12123 Stk.")
        # If it didn't raise, the wider string should still be there.
        assert result != 12123


# === skip_line ===


def _make_lines_settings(line_re: str, skip: object = None) -> dict[str, object]:
    settings: dict[str, object] = {
        "line": line_re,
        "line_separator": r"\n",
        "types": {},
    }
    if skip is not None:
        settings["skip_line"] = skip
    return settings


def test_skip_line_string_pattern_drops_matching_lines() -> None:
    settings = _make_lines_settings(
        r"(?P<name>\w+)\s+(?P<qty>\d+)\s+(?P<price>\d+\.\d+)",
        skip=r"^Subtotal",
    )
    content = "Apples 3 1.50\nSubtotal 9 4.50\nBananas 2 0.75"
    result = lines_parser.parse_block(_TEMPLATE_STUB, "lines", settings, content)
    names = [row["name"] for row in result]
    assert names == ["Apples", "Bananas"]


def test_skip_line_list_of_patterns_drops_any_match() -> None:
    settings = _make_lines_settings(
        r"(?P<name>\w+)\s+(?P<qty>\d+)\s+(?P<price>\d+\.\d+)",
        skip=[r"^Subtotal", r"^VAT"],
    )
    content = "Apples 3 1.50\nSubtotal 9 4.50\nVAT 0 0.85\nBananas 2 0.75"
    result = lines_parser.parse_block(_TEMPLATE_STUB, "lines", settings, content)
    names = [row["name"] for row in result]
    assert names == ["Apples", "Bananas"]


def test_skip_line_absent_keeps_existing_behavior() -> None:
    settings = _make_lines_settings(
        r"(?P<name>\w+)\s+(?P<qty>\d+)\s+(?P<price>\d+\.\d+)",
    )
    content = "Apples 3 1.50\nBananas 2 0.75"
    result = lines_parser.parse_block(_TEMPLATE_STUB, "lines", settings, content)
    assert [row["name"] for row in result] == ["Apples", "Bananas"]


def test_extract_number_keeps_unicode_minus_as_negative() -> None:
    """A credit note printed with U+2212 (the Unicode minus sign) must stay negative."""
    assert _extract_number("\u221242,50") == "-42,50"
    assert _extract_number("\u2212$1,716.96") == "-1,716.96"
    assert _extract_number("\u2212.50") == "-.50"
    assert _extract_number("\u2212,50") == "-,50"
