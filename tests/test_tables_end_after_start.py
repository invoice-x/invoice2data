"""``end`` of a ``tables`` entry is the first match after ``start``."""

from typing import Any

import pytest

from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.extract.plugins import tables


pytestmark = pytest.mark.windows_strict

TABLE = "Description  Price\nWidget  6.00\nGadget  4.00\n"
ROWS = {"name": ["Widget", "Gadget"], "amount_line": [6.0, 4.0]}


def _extract(
    content: str, end: str, start: str = r"Description +Price"
) -> dict[str, Any]:
    template = InvoiceTemplate(
        issuer="ACME",
        keywords=["ACME"],
        exclude_keywords=[],
        template_name="acme.yml",
        tables=[
            {
                "start": start,
                "end": end,
                "body": r"(?P<name>\w+) +(?P<amount_line>\d+\.\d\d)",
            }
        ],
    )
    output: dict[str, Any] = {}
    tables.extract(template, content, output)
    return output


def test_end_text_above_the_table_does_not_drop_the_rows() -> None:
    content = f"ACME\nSubtotal and tax are listed below\n{TABLE}Subtotal  10.00\n"

    assert _extract(content, "Subtotal") == ROWS


def test_end_text_inside_the_start_match_does_not_drop_the_rows() -> None:
    content = f"ACME\n{TABLE}Price in EUR\n"

    assert _extract(content, "Price") == ROWS


def test_end_text_only_below_the_table() -> None:
    assert _extract(f"ACME\n{TABLE}Subtotal  10.00\n", "Subtotal") == ROWS


def test_first_end_after_start_closes_the_table() -> None:
    content = f"ACME\n{TABLE}Subtotal\nShipping  1.00\nSubtotal\n"

    assert _extract(content, "Subtotal") == ROWS


@pytest.mark.parametrize("header", ["", "Subtotal and tax are listed below\n"])
def test_no_end_after_start_extracts_nothing(header: str) -> None:
    assert _extract(f"ACME\n{header}{TABLE}", "Subtotal") == {}


@pytest.mark.parametrize("end", [r"(?m)^$", r"(?<=\n)\n"])
def test_end_can_be_a_blank_line(end: str) -> None:
    # ``^`` must not match right behind the header, in the middle of its line.
    content = f"ACME\n\n{TABLE}\nShipping  1.00\n"

    assert _extract(content, end) == ROWS
