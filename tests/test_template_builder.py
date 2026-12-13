import json
import re
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from invoice2data.__main__ import main
from invoice2data.ai.template_generator import preview_template
from invoice2data.extract.candidates import find_candidates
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
