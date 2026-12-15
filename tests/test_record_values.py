"""Static values and defaults for record-producing extractors."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml

from invoice2data import extract_data
from invoice2data.extract.loader import ordered_load
from invoice2data.extract.parsers import lines
from invoice2data.extract.parsers.records import apply_static_and_defaults


class _Template:
    def coerce_type(self, value: Any, target: str) -> Any:
        return value


def test_static_and_defaults_preferred_mapping_forms() -> None:
    records = [{"name": "Widget", "qty": ""}, {"name": "Service"}]
    assert apply_static_and_defaults(
        records,
        {
            "static": {"taxes": [{"amount": 21.0}]},
            "defaults": {"qty": 1, "price_unit": 0},
        },
    ) == [
        {"name": "Widget", "qty": 1, "taxes": [{"amount": 21.0}], "price_unit": 0},
        {"name": "Service", "taxes": [{"amount": 21.0}], "qty": 1, "price_unit": 0},
    ]


def test_legacy_record_value_aliases_work_in_modern_lines_parser() -> None:
    rows = lines.parse(
        _Template(),  # type: ignore[arg-type]
        "lines",
        {
            "parser": "lines",
            "start": r"(?m)^Items$",
            "end": r"(?m)^Total$",
            "line": r"(?P<name>\w+)(?:\s+(?P<qty>\d+))?",
            "static_taxes": [{"amount": 9.0}],
            "qty_default": 1,
        },
        "Items\nCoffee 2\nShipping\nTotal\n",
    )
    assert rows == [
        {"name": "Coffee", "qty": "2", "taxes": [{"amount": 9.0}]},
        {"name": "Shipping", "qty": 1, "taxes": [{"amount": 9.0}]},
    ]


@pytest.mark.parametrize(
    "setting", ["static", "defaults", "static_taxes", "taxes_default"]
)
def test_returned_line_taxes_belong_to_their_record(
    tmp_path: Path, setting: str
) -> None:
    """Editing one returned tax leaves sibling, earlier, and later records intact."""
    taxes = [{"amount": 21.0}]
    configured = {"taxes": taxes} if setting in {"static", "defaults"} else taxes
    template = {
        "template_name": "shop",
        "keywords": ["Shop"],
        "required_fields": ["lines"],
        "fields": {
            "lines": {
                "parser": "lines",
                "start": "Items",
                "end": "Total",
                "line": r"^(?P<name>\w+) (?P<price_subtotal>[\d.]+)$",
                "types": {"price_subtotal": "float"},
                setting: configured,
            },
        },
    }
    templates = ordered_load(json.dumps([template]))
    invoice = tmp_path / "items.txt"

    def read_lines(items: str) -> list[dict[str, Any]]:
        invoice.write_text(f"Shop\nItems\n{items}\nTotal\n", encoding="utf-8")
        result = extract_data(str(invoice), templates, "text")
        assert result
        rows: list[dict[str, Any]] = result["lines"]
        return rows

    filter_row, wire_row = read_lines("Filter 10.00\nWire 20.00")
    (desk_row,) = read_lines("Desk 75.00")
    assert filter_row["taxes"] == [{"amount": 21.0}]

    filter_row["taxes"][0]["amount"] = 0.0
    (cable_row,) = read_lines("Cable 40.00")

    assert filter_row == {
        "name": "Filter",
        "price_subtotal": 10.0,
        "taxes": [{"amount": 0.0}],
    }
    assert wire_row == {
        "name": "Wire",
        "price_subtotal": 20.0,
        "taxes": [{"amount": 21.0}],
    }
    assert desk_row == {
        "name": "Desk",
        "price_subtotal": 75.0,
        "taxes": [{"amount": 21.0}],
    }
    assert cable_row == {
        "name": "Cable",
        "price_subtotal": 40.0,
        "taxes": [{"amount": 21.0}],
    }


def test_deep_static_values_belong_to_each_extracted_row(tmp_path: Path) -> None:
    """Keep native JSON nesting depth when copying values into output rows."""
    depth = 550
    details: Any = "original"
    for _ in range(depth):
        details = [details]
    template = {
        "template_name": "shop",
        "keywords": ["Shop"],
        "required_fields": ["lines"],
        "fields": {
            "lines": {
                "parser": "lines",
                "start": "Items",
                "end": "Total",
                "line": r"^(?P<name>\w+)$",
                "static": {"details": details},
            },
        },
    }
    invoice = tmp_path / "items.txt"
    invoice.write_text("Shop\nItems\nFilter\nWire\nTotal\n", encoding="utf-8")
    result = extract_data(
        str(invoice), ordered_load(json.dumps([template])), "text", raise_on_error=True
    )
    first, second = (row["details"] for row in result["lines"])

    for _ in range(depth - 1):
        (first,) = first
        (second,) = second
    first[0] = "changed"
    assert second == ["original"]


def test_record_copies_preserve_yaml_aliases_within_a_row() -> None:
    """Keep shared references and cycles local to each record, including YAML pairs."""
    settings = yaml.safe_load(
        "static:\n"
        "  details: !!pairs\n"
        "    - tax: &tax {amount: 21}\n"
        "    - loop: &loop [*loop]\n"
        "defaults:\n"
        "  tax: *tax\n"
    )
    first, second = apply_static_and_defaults([{}, {}], settings)
    first["tax"]["amount"] = 0

    assert first["details"][0] == ("tax", {"amount": 0})
    assert second["details"][0] == ("tax", {"amount": 21})
    assert settings["defaults"]["tax"] == {"amount": 21}
    first_loop = first["details"][1][1]
    second_loop = second["details"][1][1]
    assert first_loop[0] is first_loop
    assert second_loop[0] is second_loop
    assert first_loop is not second_loop


def test_yaml_alias_shared_by_a_mapping_key_and_field(tmp_path: Path) -> None:
    """Preserve a date used as both a mapping key and a default field value."""
    templates = ordered_load(
        "- template_name: shop\n"
        "  keywords: [Shop]\n"
        "  required_fields: [lines]\n"
        "  fields:\n"
        "    lines:\n"
        "      parser: lines\n"
        "      start: Items\n"
        "      end: Total\n"
        "      line: '^(?P<name>\\w+)$'\n"
        "      static:\n"
        "        schedule: {&day 2026-12-16: [21]}\n"
        "      defaults:\n"
        "        effective_date: *day\n",
        loader=yaml.safe_load,
    )
    invoice = tmp_path / "items.txt"
    invoice.write_text("Shop\nItems\nFilter\nWire\nTotal\n", encoding="utf-8")
    result = extract_data(str(invoice), templates, "text", raise_on_error=True)
    first, second = result["lines"]
    (first_key,) = first["schedule"]
    (second_key,) = second["schedule"]

    assert first_key == second_key == date(2026, 12, 16)
    assert first_key is first["effective_date"]
    assert second_key is second["effective_date"]
    first["schedule"][first_key].append(24)
    assert second["schedule"] == {second_key: [21]}


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({"defaults": {"qty": 1}}, [0, 1, 2, -1]),
        ({"types": {"qty": "float"}, "qty_default": "each"}, [0.0, "each", 2.0, -1.0]),
        ({"static_qty": 0, "defaults": {"qty": 1}}, [0, 0, 0, 0]),
        ({}, [0, 0, 2, -1]),
    ],
)
def test_numeric_line_defaults(
    tmp_path: Path, options: dict[str, Any], expected: list[Any]
) -> None:
    """Keep printed and static zeros while filling only blank quantities."""
    invoice = tmp_path / "items.txt"
    invoice.write_text("Shop\nItems\nA|0\nB|\nC|2\nD|-1\nTotal\n", encoding="utf-8")
    rule = {
        "parser": "lines",
        "start": "Items",
        "end": "Total",
        "line": r"^(?P<name>\w+)\|(?P<qty>-?\d*)$",
        "types": {"qty": "int"},
        **options,
    }
    template = {
        "template_name": "shop",
        "keywords": ["Shop"],
        "fields": {"lines": rule},
        "required_fields": ["lines"],
    }
    result = extract_data(str(invoice), ordered_load(json.dumps([template])), "text")
    assert result["lines"] == [
        {"name": name, "qty": qty} for name, qty in zip("ABCD", expected, strict=True)
    ]


def test_modern_rules_inherit_record_values() -> None:
    rows = lines.parse(
        _Template(),  # type: ignore[arg-type]
        "lines",
        {
            "parser": "lines",
            "static": {"taxes": [{"amount": 21.0}]},
            "defaults": {"qty": 1},
            "rules": [
                {
                    "start": r"(?m)^Items$",
                    "end": r"(?m)^Total$",
                    "line": r"(?P<name>\w+)",
                }
            ],
        },
        "Items\nService\nTotal\n",
    )
    assert rows == [{"name": "Service", "taxes": [{"amount": 21.0}], "qty": 1}]


def test_no_newline_and_append_on_line_are_opt_in_lines_options() -> None:
    rows = lines.parse_block(
        _Template(),  # type: ignore[arg-type]
        "lines",
        {
            "first_line": r"ITEM (?P<name>\w+)",
            "line": r"QTY (?P<qty>\d+)",
            "line_separator": r"\n",
            "no_newline_fields": ["name"],
            "append_on_line": True,
        },
        "ITEM One\nQTY 1\nITEM Two\nQTY 2\n",
    )
    assert rows == [{"name": "One", "qty": "1"}, {"name": "Two", "qty": "2"}]


def test_no_newline_fields_concatenates_selected_continuations() -> None:
    rows = lines.parse_block(
        _Template(),  # type: ignore[arg-type]
        "lines",
        {
            "first_line": r"ITEM (?P<name>\w+)",
            "line": r"MORE (?P<name>\w+)",
            "last_line": r"QTY (?P<qty>\d+)",
            "line_separator": r"\n",
            "no_newline_fields": ["name"],
        },
        "ITEM One\nMORE Extra\nQTY 1\n",
    )
    assert rows == [{"name": "OneExtra", "qty": "1"}]


def test_bare_static_and_defaults_do_not_crash() -> None:
    """`static:` / `defaults:` with no value parse to `None` in YAML.

    The helper should treat that as an empty mapping, not raise ``TypeError``
    from ``dict.update(None)``.
    """
    records = [{"name": "Widget"}]
    assert apply_static_and_defaults(records, {"static": None, "defaults": None}) == [
        {"name": "Widget"}
    ]
