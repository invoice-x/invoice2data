"""An optional named group in a ``tables`` body can be absent from a row."""

from pathlib import Path

from invoice2data import extract_data
from invoice2data.extract.loader import ordered_load


def test_row_without_an_optional_amount_or_date_keeps_the_table(
    tmp_path: Path,
) -> None:
    invoice = tmp_path / "invoice.txt"
    invoice.write_text(
        "ACME\nSTART\npaper 45.00 5.00 2026-11-01\ntoner 80.00\nEND\n",
        encoding="utf-8",
    )
    templates = ordered_load(
        r"""[{
            "template_name": "acme.json",
            "keywords": ["ACME"],
            "required_fields": ["name"],
            "fields": {},
            "tables": [{
                "start": "START",
                "end": "END",
                "body": "(?P<name>[a-z]+) (?P<amount_untaxed>[\\d.]+)(?: (?P<amount_discount>[\\d.]+) (?P<date_delivery>[\\d-]+))?"
            }]
        }]"""
    )

    output = extract_data(str(invoice), templates=templates)

    assert output["name"] == ["paper", "toner"]
    assert output["amount_untaxed"] == [45.0, 80.0]
    assert output["amount_discount"] == [5.0, None]
    assert output["date_delivery"][1] is None
