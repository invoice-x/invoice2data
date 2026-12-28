import json
import re
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from invoice2data.__main__ import main
from invoice2data.ai.template_generator import preview_template
from invoice2data.extract.candidates import find_candidates
from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.extract.loader import prepare_template
from invoice2data.extract.template_builder import field_regex_from_candidate
from invoice2data.extract.template_builder import suggested_template
from invoice2data.extract.template_builder import to_yaml


SAMPLE = "ACME Corp\nInvoice number: INV-42\nDate: 2024-05-07\nTotal: 121.00\n"


def test_suggested_template_builds_fields_and_issuer() -> None:
    template = suggested_template(SAMPLE)
    assert template["issuer"] == "ACME Corp"
    assert template["keywords"] == ["ACME Corp"]
    assert "date" in template["fields"]
    assert "amount" in template["fields"]


def test_suggested_template_regexes_capture_via_preview() -> None:
    template = suggested_template(SAMPLE)
    preview = preview_template(template, SAMPLE)
    assert preview["date"] == "2024-05-07"
    assert preview["amount"] == "121.00"


@pytest.mark.parametrize(
    ("date", "next_date"),
    [
        ("6 September 2026", "11 October 2026"),
        ("May 12, 2026", "June 3, 2026"),
        ("6-Sept-2026", "9-Oct-2026"),
    ],
)
def test_draft_captures_month_names(date: str, next_date: str) -> None:
    text = SAMPLE.replace("2024-05-07", date)
    template = suggested_template(text)
    assert preview_template(template, text)["date"] == date
    saved = yaml.safe_load(to_yaml(template))
    assert re.findall(saved["fields"]["date"], text.replace(date, next_date)) == [
        next_date
    ]


def test_draft_captures_french_month_with_dateparser() -> None:
    pytest.importorskip("dateparser")
    text = SAMPLE.replace("Date: 2024-05-07", "Date de facture : 12 février 2026")
    assert preview_template(suggested_template(text), text)["date"] == "12 février 2026"


def test_field_regex_anchors_on_label() -> None:
    amount = next(c for c in find_candidates(SAMPLE) if c.kind == "amount")
    pattern = field_regex_from_candidate(SAMPLE, amount)
    match = re.search(pattern, SAMPLE)
    assert match is not None
    assert match.group(1) == "121.00"


def test_bic_value_pattern_only_captures_bic_shape() -> None:
    """A suggested BIC regex must not slurp arbitrary alphanumeric blobs.

    Regression: the value pattern used to be ``[A-Z0-9]+`` which, when the
    suggestion was later applied to a fresh PDF, gobbled adjacent uppercase
    tokens (order codes, postal codes, single letters). Now the ISO-9362
    shape is enforced at extraction time.
    """
    text = "ACME Corp\nInvoice #ORDER12345\nBank: DEUTDEFFXXX\n"
    template = suggested_template(text)
    bic_pattern = template["fields"].get("bic")
    assert bic_pattern, "expected a bic suggestion"
    matches = re.findall(bic_pattern, text)
    assert matches == ["DEUTDEFFXXX"], (
        f"tight pattern should only capture the actual BIC; got {matches!r}"
    )
    # Explicitly: an 8-char order code alone should NOT match the bic pattern
    # even without any surrounding label anchor.
    from invoice2data.extract.template_builder import _VALUE_PATTERNS

    assert re.fullmatch(_VALUE_PATTERNS["bic"], "ORDER123") is None
    assert re.fullmatch(_VALUE_PATTERNS["bic"], "DEUTDEFF") is not None
    assert re.fullmatch(_VALUE_PATTERNS["bic"], "DEUTDEFFXXX") is not None


def test_to_yaml_roundtrips() -> None:
    template = {
        "issuer": "ACME",
        "keywords": ["ACME"],
        "fields": {"date": r"Date:\s*(\S+)"},
    }
    assert yaml.safe_load(to_yaml(template)) == template


def test_cli_new_template_writes_yaml(tmp_path) -> None:  # type: ignore[no-untyped-def]
    sample = tmp_path / "sample.txt"
    sample.write_text(SAMPLE, encoding="utf-8")
    out = tmp_path / "acme.yml"

    result = CliRunner().invoke(
        main,
        ["--new-template", str(sample), "--template-out", str(out)],
        input="y\n",
    )

    assert result.exit_code == 0, result.output
    assert out.exists()
    loaded = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert loaded["issuer"] == "ACME Corp"
    assert "amount" in loaded["fields"]


@pytest.mark.parametrize(
    ("issuer", "neighbor"),
    [("Fen (West) Ltd", "Fen West Ltd"), ("A.B Supply", "AXB Supply")],
)
def test_cli_draft_matches_literal_supplier(
    tmp_path: Path, issuer: str, neighbor: str
) -> None:
    """The saved draft matches the sampled supplier and rejects a similar name."""
    templates = tmp_path / "templates"
    templates.mkdir()
    sample = tmp_path / "sample.txt"
    other = tmp_path / "other.txt"
    sample.write_text(SAMPLE.replace("ACME Corp", issuer), encoding="utf-8")
    other.write_text(
        SAMPLE.replace("ACME Corp", neighbor).replace("INV-42", "INV-43"),
        encoding="utf-8",
    )
    runner = CliRunner()
    drafted = runner.invoke(
        main,
        [
            "--input-reader",
            "text",
            "--new-template",
            str(sample),
            "--template-out",
            str(templates / "draft.yml"),
        ],
        input="y\n",
    )
    assert drafted.exit_code == 0, drafted.output
    output = tmp_path / "invoices.json"
    extracted = runner.invoke(
        main,
        [
            "--input-reader",
            "text",
            "--template-folder",
            str(templates),
            "--exclude-built-in-templates",
            "--output-format",
            "json",
            "--output-name",
            str(output),
            str(sample),
            str(other),
        ],
    )
    assert extracted.exit_code == 0, extracted.output
    rows = json.loads(output.read_text(encoding="utf-8"))
    assert [(row["invoice_number"], row["issuer"]) for row in rows] == [
        ("INV-42", issuer)
    ]


def _draft_and_read(tmp_path: Path, sample: str, invoice: str) -> tuple[str, float]:
    """Draft a template from ``sample``, then read ``invoice`` with it via the CLI."""
    templates = tmp_path / "templates"
    templates.mkdir()
    draft = templates / "draft.yml"
    sample_file = tmp_path / "sample.txt"
    sample_file.write_text(sample, encoding="utf-8")
    invoice_file = tmp_path / "invoice.txt"
    invoice_file.write_text(invoice, encoding="utf-8")
    output = tmp_path / "invoice.json"
    reader = ["--input-reader", "text"]
    runner = CliRunner()
    drafted = runner.invoke(
        main,
        [*reader, "--new-template", str(sample_file), "--template-out", str(draft)],
        input="y\n",
    )
    assert drafted.exit_code == 0, drafted.output
    extracted = runner.invoke(
        main,
        [
            *reader,
            "--template-folder",
            str(templates),
            "--exclude-built-in-templates",
            "--output-format",
            "json",
            "--output-name",
            str(output),
            str(invoice_file),
        ],
    )
    assert extracted.exit_code == 0, extracted.output
    rows = json.loads(output.read_text(encoding="utf-8"))
    return draft.read_text(encoding="utf-8"), rows[0]["amount"]


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("121,00", 121.0),
        ("1.234,56", 1234.56),
        ("12.345.678,90", 12345678.9),
        ("1 234,56", 1234.56),
        ("\u20ac121,00", 121.0),
        ("121,00 \u20ac", 121.0),
        ("121,00, payable now", 121.0),
        # A number next to the amount is not part of it.
        ("121,00 500 pcs", 121.0),
        ("1 234,56 789,00", 1234.56),
    ],
)
def test_cli_draft_reads_decimal_comma(
    tmp_path: Path, printed: str, expected: float
) -> None:
    """The saved draft reads the amount of its own sample."""
    text = SAMPLE.replace("121.00", printed)
    draft, amount = _draft_and_read(tmp_path, text, text)
    assert yaml.safe_load(draft)["options"] == {"decimal_separator": ","}
    assert amount == expected


@pytest.mark.parametrize(
    ("printed", "expected"),
    [("1 234,56", 1234.56), ("1.234,56", 1234.56), ("1.234", 1234.0)],
)
def test_cli_decimal_comma_draft_reads_next_invoice(
    tmp_path: Path, printed: str, expected: float
) -> None:
    """A draft from ``121,00`` also reads larger amounts of the same supplier."""
    sample = SAMPLE.replace("121.00", "121,00")
    invoice = SAMPLE.replace("121.00", printed)
    assert _draft_and_read(tmp_path, sample, invoice)[1] == expected


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("121.00", 121.0),
        ("1,234.56", 1234.56),
        # Indian grouping: the comma before two digits is not a decimal sign.
        ("1,00,000.00", 100000.0),
        ("1,23,456", 123456.0),
    ],
)
def test_cli_draft_with_decimal_point_is_unchanged(
    tmp_path: Path, printed: str, expected: float
) -> None:
    """Without a decimal comma the draft holds no options and the plain pattern."""
    text = SAMPLE.replace("121.00", printed)
    draft, amount = _draft_and_read(tmp_path, text, text)
    assert draft == (
        "issuer: ACME Corp\n"
        "keywords:\n"
        "- ACME Corp\n"
        "fields:\n"
        "  date: Date:\\s*(\\d[\\d/.\\-]+\\d)\n"
        "  amount: Total:\\s*([\\d.,]+)\n"
        "  invoice_number: Invoice\\s+number\\s*[:.#=\\-]?\\s*"
        "((?=[A-Za-z0-9.\\-/]*\\d)[A-Za-z0-9][A-Za-z0-9.\\-/]{2,20})\n"
    )
    assert amount == expected


def test_draft_with_both_signs_follows_the_total() -> None:
    """The largest amount, which becomes the ``amount`` field, decides."""
    point = suggested_template("ACME\nUnit: 9,50\nTotal: 19.00\n")
    comma = suggested_template("ACME\nUnit: 9.50\nTotal: 19,00\n")
    assert "options" not in point
    assert comma["options"] == {"decimal_separator": ","}


def _read_with_draft(sample: str, invoice: str) -> float:
    """Draft from ``sample`` in memory, then read the amount of ``invoice``."""
    saved = yaml.safe_load(to_yaml(suggested_template(sample)))
    draft = prepare_template({**saved, "template_name": "draft.yml"})
    assert draft is not None
    amount: float = InvoiceTemplate(draft).extract(invoice, "", None)["amount"]
    return amount


@pytest.mark.parametrize(
    ("printed", "after", "expected"),
    [
        ("1 234.56", "", 1234.56),
        ("12 345 678.90", "", 12345678.9),
        ("1 800.00", " EUR", 1800.0),
        ("950.00", "", 950.0),
        # A number next to the amount is not part of it.
        ("1 234.56", " 789.00", 1234.56),
        ("950.00", " 500 pcs", 950.0),
    ],
)
@pytest.mark.parametrize(
    ("group", "decimal"),
    [
        ("'", "."),
        ("\u2019", "."),
        ("'", ","),
        (" ", "."),
        ("\u00a0", ","),
        ("\u202f", ","),
        ("\u202f", "."),
    ],
)
def test_draft_from_grouped_total_reads_next_invoice(
    group: str, decimal: str, printed: str, after: str, expected: float
) -> None:
    """A draft from ``1'234.56`` or ``1 234.56`` also reads larger and smaller ones."""
    signs = str.maketrans({" ": group, ".": decimal})
    invoice = SAMPLE.replace("121.00", printed.translate(signs) + after)
    for total in ("1 234.56", "12 345 678.90"):
        sample = SAMPLE.replace("121.00", total.translate(signs))
        assert _read_with_draft(sample, invoice) == expected


def test_draft_from_apostrophes_reads_whole_francs() -> None:
    """Swiss totals often print a dash, or nothing, instead of the cents."""
    sample = SAMPLE.replace("121.00", "1'234.56")
    assert _read_with_draft(sample, SAMPLE.replace("121.00", "1'800.-")) == 1800.0


def test_no_break_space_is_visible_in_the_draft() -> None:
    """A no-break space looks like a space in YAML, so the draft escapes it."""
    draft = to_yaml(suggested_template(SAMPLE.replace("121.00", "1\u202f234,56")))
    assert draft.isascii()


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Plots: 100 250'000.00", 250000.0),
        ("Total '26 1'234.56", 1234.56),
        # Numbers on two lines or in two tabbed columns are not one amount.
        ("Unit: 3\n150.00\nTotal: 121.00", 121.0),
        ("Unit: 3\t150.00\nTotal: 121.00", 121.0),
        ("Unit: 2 150\u202f000.00\nTotal: 121.00", 121.0),
        ("Unit: 2\u00a0150,000.00\nTotal: 121.00", 121.0),
        ("Unit: 1\u00a0278.61 40.39 319.00\nTotal: 319.00", 319.0),
        ("Total: 1 234.56\nPaid: 100.00", 1234.56),
        # A quantity one space before a price is no problem below a larger total.
        ("Unit: 2 150.00\nTotal: 4300.00", 4300.0),
    ],
)
def test_draft_does_not_join_separate_numbers(line: str, expected: float) -> None:
    text = SAMPLE.replace("Total: 121.00", line)
    assert _read_with_draft(text, text) == expected


def test_draft_does_not_join_quantity_and_price() -> None:
    """In a table row, the space after the quantity is not a group sign."""
    draft = suggested_template("ACME\nTotal 1 278.61 40.39 319.00\n")
    assert draft["fields"]["amount"] == r"Total\s*([\d.,]+)"


@pytest.mark.parametrize("printed", ["121,00", "1.234,56", "1 234,56"])
def test_draft_with_decimal_comma_is_unchanged(printed: str) -> None:
    draft = suggested_template(SAMPLE.replace("121.00", printed))
    assert draft["options"] == {"decimal_separator": ","}
    assert draft["fields"]["amount"] == (
        r"Total:\s*((?:\d{1,3}(?: \d{3})+|[\d.]+),\d{2}(?![.,]?\d)|[\d.,]+)"
    )
