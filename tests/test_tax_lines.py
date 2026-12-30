"""Tests for tax-line extraction and computation."""

from pathlib import Path

import pytest

from invoice2data import extract_data
from invoice2data.extract.invoice_template import _apply_tax_to_lines
from invoice2data.extract.invoice_template import _compute_line_tax
from invoice2data.extract.invoice_template import _validate_tax_total
from invoice2data.extract.loader import read_templates
from invoice2data.input import text


@pytest.mark.parametrize(
    ("template_name", "header"),
    [
        ("be.eg_retail.yml", "EG Retail BE0406"),
        ("nl.esso_eg_services.yml", "eur EG GROUP"),
        ("nl.momentsenmore.yml", "Moments Vissers NL815"),
        ("nl.shell_nederland.yml", "Shell BON NL €"),
    ],
)
def test_fuel_receipt_extracts_printed_vat_rows(
    tmp_path: Path, template_name: str, header: str
) -> None:
    """Keep product records and read both VAT rates from the summary block."""
    template = next(t for t in read_templates() if t["template_name"] == template_name)
    receipt = (
        f"{header}\n"
        "Rekeningnummer: 7477\nNL123456789B12\n"
        "BEDRAG\nE10 x € 12,10\nPOMP 3 5,00 L x  € 2,420\n"
        "TOTAAL € 17,56\n"
        # The printed €2.11 differs from the calculated €2.10.
        "BTW type\n1 21,00 € 10,00 € 2,11\n2 09.00 € 5.00 € 0.45\n"
        "12-11-2026 10:00:00\n3 00,00 € 0,00 € 0,00\n"
    )
    sample = tmp_path / "receipt.txt"
    sample.write_text(receipt, encoding="utf-8")
    result = extract_data(str(sample), templates=[template], input_module=text)
    assert result
    assert result.get("tax_lines") == [
        {
            "line_tax_code": "1",
            "line_tax_percent": 21.0,
            "price_subtotal": 10.0,
            "line_tax_amount": 2.11,
        },
        {
            "line_tax_code": "2",
            "line_tax_percent": 9.0,
            "price_subtotal": 5.0,
            "line_tax_amount": 0.45,
        },
    ]

    # Keep the amounts in the text so only recognition of the summary changes.
    sample.write_text(receipt.replace("BTW type", "Other amounts"), encoding="utf-8")
    control = extract_data(str(sample), templates=[template], input_module=text)
    assert control and control["lines"]
    assert not control.get("tax_lines")
    assert {key: value for key, value in result.items() if key != "tax_lines"} == {
        key: value for key, value in control.items() if key != "tax_lines"
    }


def test_line_tax_amount_computed_for_tax_lines() -> None:
    output = {"tax_lines": [{"price_subtotal": 100.0, "line_tax_percent": 21.0}]}
    _compute_line_tax(output)
    assert output["tax_lines"][0]["line_tax_amount"] == 21.0


@pytest.mark.parametrize(
    ("subtotal", "percent", "tax"),
    [
        # Half a cent goes up (these are 0.105, 0.285, 0.015 and 0.825) ...
        (0.5, 21.0, 0.11),
        (1.5, 19.0, 0.29),
        (0.15, 10.0, 0.02),
        (3.3, 25.0, 0.83),
        # ... also on a credit note, so that it cancels the invoice.
        (-0.5, 21.0, -0.11),
        # Less than half a cent goes down (0.1029).
        (0.49, 21.0, 0.1),
    ],
)
def test_computed_tax_rounds_half_a_cent_up(
    subtotal: float, percent: float, tax: float
) -> None:
    output = {
        "tax_lines": [{"price_subtotal": subtotal, "line_tax_percent": percent}],
        "lines": [{"price_subtotal": subtotal}],
    }
    _apply_tax_to_lines(output)
    _compute_line_tax(output)
    assert output["tax_lines"][0]["line_tax_amount"] == tax
    assert output["lines"][0]["line_tax_amount"] == tax


def test_existing_line_tax_amount_not_overwritten() -> None:
    output = {
        "tax_lines": [
            {"price_subtotal": 100.0, "line_tax_percent": 21.0, "line_tax_amount": 20.5}
        ]
    }
    _compute_line_tax(output)
    assert output["tax_lines"][0]["line_tax_amount"] == 20.5


def test_product_lines_are_left_untouched() -> None:
    output = {"lines": [{"price_subtotal": 100.0, "line_tax_percent": 21.0}]}
    _compute_line_tax(output)
    assert "line_tax_amount" not in output["lines"][0]


@pytest.mark.parametrize("amounts", [[0.0], [2.5, -2.5]])
def test_zero_tax_total_warns_on_mismatch(
    amounts: list[float], caplog: pytest.LogCaptureFixture
) -> None:
    output = {
        "tax_lines": [{"line_tax_amount": amount} for amount in amounts],
        "amount_tax": 1.25,
    }

    _validate_tax_total(output, "receipt.yml")

    assert (
        "tax_lines total (0.00) does not match amount_tax (1.25) in receipt.yml"
        in caplog.messages
    )


@pytest.mark.parametrize(
    ("tax_lines", "amount_tax"),
    [
        ([], 1.25),
        ([{}, {"line_tax_amount": "unknown"}], 1.25),
        ([{"line_tax_amount": 0}], 0.0),
        ([{"line_tax_amount": 0}], 0.02),
    ],
)
def test_missing_or_matching_tax_total_does_not_warn(
    tax_lines: list[dict[str, object]],
    amount_tax: float,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _validate_tax_total(
        {"tax_lines": tax_lines, "amount_tax": amount_tax}, "receipt.yml"
    )

    assert not caplog.messages
