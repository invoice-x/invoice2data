"""``group`` on a ``tables`` field when the body matches a single row, or none."""

from typing import Any

import pytest

from invoice2data.extract.invoice_template import InvoiceTemplate
from invoice2data.extract.plugins import tables


pytestmark = pytest.mark.windows_strict


def _template(group: str, extra: dict[str, Any] | None = None) -> InvoiceTemplate:
    return InvoiceTemplate(
        [
            ("issuer", "test"),
            ("keywords", ["test"]),
            ("exclude_keywords", []),
            ("template_name", "test.yml"),
            (
                "options",
                {
                    "currency": "EUR",
                    "date_formats": [],
                    "languages": [],
                    "decimal_separator": ".",
                    "remove_whitespace": False,
                    "remove_accents": False,
                    "lowercase": False,
                    "replace": [],
                },
            ),
            (
                "tables",
                [
                    {
                        "start": "START",
                        "end": "END",
                        "body": r"(?P<qty>\d+\.\d\d)\s+(?P<name>\w+)",
                        "types": {"qty": "float"},
                        "fields": {
                            "qty": {"group": group},
                            "name": {"group": "join"},
                            **(extra or {}),
                        },
                    }
                ],
            ),
        ]
    )


def _extract(
    content: str, group: str = "sum", extra: dict[str, Any] | None = None
) -> dict[str, Any]:
    output: dict[str, Any] = {}
    tables.extract(_template(group, extra), content, output)
    return output


def test_group_sum_with_several_rows() -> None:
    output = _extract("START\n1.50 a\n2.50 b\nEND")
    assert output["qty"] == 4.0
    assert output["name"] == ["a b"]


def test_group_sum_with_a_single_row() -> None:
    output = _extract("START\n1.50 a\nEND")
    assert output["qty"] == 1.5


def test_group_join_with_a_single_row_keeps_the_whole_value() -> None:
    output = _extract("START\n1.50 abc\nEND")
    assert output["name"] == ["abc"]


def test_group_first_with_a_single_row() -> None:
    output = _extract("START\n3.25 a\nEND", group="first")
    assert output["qty"] == 3.25


def test_group_on_a_field_the_body_never_captures_is_skipped() -> None:
    output = _extract("START\n1.50 a\n2.50 b\nEND", extra={"missing": {"group": "sum"}})
    assert "missing" not in output
