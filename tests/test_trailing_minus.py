"""Credit rows with the minus sign behind the number, as SAP forms print them."""

from pathlib import Path
from typing import Any

import pytest

from invoice2data import extract_data
from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.input import text


ROW = r"(?P<name>\w+) (?P<qty>\d+[-\u2212]?) (?P<amount_line>[\d.,]+[-\u2212]?)"


def _extract(tmp_path: Path, minus: str, **template: Any) -> dict[str, Any]:
    invoice = tmp_path / "invoice.txt"
    rows = f"bolt 2 1.100,00\nnut 1{minus} 1.049,50{minus}"
    invoice.write_text(f"ACME\nItems\n{rows}\nEnd\n", encoding="utf-8")
    base: dict[str, Any] = {
        "template_name": "acme.yml",
        "keywords": ["ACME"],
        "exclude_keywords": [],
        "required_fields": [],
        "priority": 5,
        "fields": {},
        "options": {"decimal_separator": ","},
    }
    return extract_data(
        str(invoice),
        templates=[InvoiceTemplate({**base, **template})],
        input_module=text,
    )


@pytest.mark.parametrize("minus", ["-", "\u2212"])
def test_lines_keep_trailing_minus(tmp_path: Path, minus: str) -> None:
    lines = {
        "parser": "lines",
        "start": "Items",
        "end": "End",
        "line": f"^{ROW}$",
        "types": {"qty": "int", "amount_line": "float"},
    }
    output = _extract(tmp_path, minus, fields={"lines": lines})

    assert output["lines"] == [
        {"name": "bolt", "qty": 2, "amount_line": 1100.0},
        {"name": "nut", "qty": -1, "amount_line": -1049.5},
    ]


@pytest.mark.parametrize("minus", ["-", "\u2212"])
def test_tables_keep_trailing_minus(tmp_path: Path, minus: str) -> None:
    table = {"start": "Items", "end": "End", "body": ROW, "types": {"qty": "int"}}
    output = _extract(tmp_path, minus, tables=[table])

    assert output["qty"] == [2, -1]
    assert output["amount_line"] == [1100.0, -1049.5]
