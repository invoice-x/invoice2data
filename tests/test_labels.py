"""Label-driven field detection for the template builder."""

import re

import pytest

from invoice2data.extract.labels import find_labeled_fields
from invoice2data.extract.template_builder import _labeled_regex
from invoice2data.extract.template_builder import preview_field
from invoice2data.extract.template_builder import suggested_template


SAMPLE = """ACME B.V.
Invoice No: 2024-00123
Invoice Date: 2024-05-12
Due Date: 2024-06-11
BTW: NL123456789B01
KVK: 12345678
IBAN: NL91 ABNA 0417 1643 00
BIC: ABNANL2A
Total Due: 1.234,56
"""


def test_detects_labeled_fields() -> None:
    found = find_labeled_fields(SAMPLE)
    assert found["invoice_number"].value == "2024-00123"
    assert found["date"].value == "2024-05-12"
    assert found["date_due"].value == "2024-06-11"
    assert found["vat"].value == "NL123456789B01"
    assert found["partner_coc"].value == "12345678"  # digits-only: needs the KVK label
    assert found["bic"].value == "ABNANL2A"
    assert found["iban"].value.startswith("NL91 ABNA")


def test_multilingual_label_maps_to_canonical_field() -> None:
    found = find_labeled_fields("TVA FR12345678901\nChamber of Commerce 99887766")
    assert found["vat"].value == "FR12345678901"  # TVA -> vat
    assert found["partner_coc"].value == "99887766"  # CoC synonym -> partner_coc


def test_due_date_not_confused_with_date() -> None:
    found = find_labeled_fields("Due Date: 2024-06-11\nDate: 2024-05-12")
    assert found["date_due"].value == "2024-06-11"
    assert found["date"].value == "2024-05-12"


def test_generated_regex_round_trips() -> None:
    # Every label-anchored regex must actually capture its value from the source.
    for match in find_labeled_fields(SAMPLE).values():
        pattern = _labeled_regex(match)
        m = re.search(pattern, SAMPLE)
        assert m is not None, pattern
        assert m.group(1).strip() == match.value


def test_builder_includes_label_only_fields() -> None:
    template = suggested_template(SAMPLE)
    # partner_coc + invoice_number are identifiable only via their labels.
    assert "partner_coc" in template["fields"]
    assert "invoice_number" in template["fields"]
    # The drafted field captures (and cleans) the value.
    assert preview_field(template["fields"]["partner_coc"], SAMPLE) == "12345678"


def test_vat_cleanup_strips_separators() -> None:
    template = suggested_template("ACME\nBTW: NL12.34.56.789.B01\n")
    spec = template["fields"]["vat"]
    assert isinstance(spec, dict)  # cleanup -> field dict with replace
    assert preview_field(spec, "BTW: NL12.34.56.789.B01") == "NL123456789B01"


def test_coc_cleanup_keeps_only_digits() -> None:
    template = suggested_template("ACME\nKvK: 12345678 Amsterdam\n")
    assert preview_field(
        template["fields"]["partner_coc"], "KvK 12345678 Amsterdam"
    ) == ("12345678")


def test_date_label_does_not_grab_zip_and_partial_date() -> None:
    r"""Date label must not span a ZIP + partial date.

    Regression: `\d[\d /.\-]{6,12}\d` was loose enough to match a run
    like '18503 04/04' as one 'date', so a nearby ``Date`` label captured
    a span starting inside an address block. Require a real separator
    between date parts.
    """
    text = "Vendor Ltd\nFremont CA 94538\n18503 United States\nDate: 03/20/2023\n"
    found = find_labeled_fields(text)
    # The label match must capture ONLY the actual date, not the ZIP.
    assert found["date"].value == "03/20/2023", found["date"].value


def test_date_label_accepts_month_name_with_dashes() -> None:
    """Real-world formats like `6-sept-2026` and `6.9.2026` must match."""
    for value in ("6-sept-2026", "6 Sept 2026", "6.sep.2026", "06/09/26"):
        found = find_labeled_fields("Invoice Date: %s\n" % value)
        assert found.get("date") is not None, value
        assert found["date"].value == value, (value, found["date"].value)


@pytest.mark.parametrize(
    ("header", "number"),
    [
        ("Facture n° FA2026-001\nDate de facture : 05/03/2026", "FA2026-001"),
        ("FACTURE 2026-03-0042\nDATE DE FACTURE : 05.03.2026", "2026-03-0042"),
        ("Date of invoice: 2026-03-05\nInvoice No: INV-77", "INV-77"),
        ("Datum factuur: 05-03-2026\nFactuurnummer: 20260077", "20260077"),
        # An explicit label wins over the bare word (from compare/free_fiber.pdf).
        ("Total facture 24.99\nFacture n°562044387", "562044387"),
        # Next to an explicit label a number may look like a date.
        ("Date of invoice: 28/03/2026\nInvoice No: 12/03/2026", "12/03/2026"),
        ("Date de facture : 28/03/2026\nNuméro de facture : 12/03/2026", "12/03/2026"),
        ("Date de facture : 28/03/2026\nN° de facture : 12/03/2026", "12/03/2026"),
        ("Date facture : 28/03/2026\nN° facture : 12/03/2026", "12/03/2026"),
    ],
)
def test_invoice_date_is_not_the_invoice_number(header: str, number: str) -> None:
    """A bare "facture" must not capture the date in "Date de facture : ...".

    Checked with ``findall``: extraction returns every match of the drafted regex.
    """
    match = find_labeled_fields(header)["invoice_number"]
    assert re.findall(_labeled_regex(match), header) == [number]


def test_invoice_date_alone_gives_no_invoice_number() -> None:
    assert "invoice_number" not in find_labeled_fields("Date de facture : 05/03/2026")
