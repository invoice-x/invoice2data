"""Common post-processing for parsers that produce record dictionaries."""

from copy import deepcopy
from itertools import chain
from typing import Any


def _copy_record_value(value: Any, memo: dict[int, Any]) -> Any:
    """Copy a configured value without recursing through native containers.

    Args:
        value (Any): A static or default value assigned to the record.
        memo (dict[int, Any]): Copies already allocated for this record.

    Returns:
        Any: A value owned by the record.
    """
    pending = [(value, False)]
    mutable = []
    while pending:
        item, expanded = pending.pop()
        key = id(item)
        if key in memo:
            continue
        kind = type(item)
        if kind is tuple:
            # YAML pairs contain tuples. Assemble them after their children.
            if expanded:
                memo[key] = tuple(memo[id(child)] for child in item)
                continue
            pending.append((item, True))
            children = item
        elif kind is list or kind is dict:
            # Register a shell before visiting children so aliases can cycle.
            memo[key] = kind()
            mutable.append(item)
            children = item if kind is list else chain(item.keys(), item.values())
        else:
            memo[key] = deepcopy(item, memo)
            continue
        pending.extend((child, False) for child in children)

    for item in mutable:
        copied = memo[id(item)]
        if type(item) is list:
            copied.extend(memo[id(child)] for child in item)
        else:
            copied.update(
                (memo[id(key)], memo[id(child)]) for key, child in item.items()
            )
    return memo[id(value)]


def apply_static_and_defaults(
    records: list[dict[str, Any]], settings: dict[str, Any]
) -> list[dict[str, Any]]:
    """Apply declarative static values and fallbacks to each extracted record.

    ``static`` and ``defaults`` are the preferred mapping forms.  The
    ``static_<field>`` and ``<field>_default`` aliases are retained for
    templates that predate the field-based lines parser. Apply static values
    first, then fill absent or empty values from defaults. Each record owns
    its own copies of the assigned values.
    """
    static = {
        key.removeprefix("static_"): value
        for key, value in settings.items()
        if key.startswith("static_")
    }
    # `settings.get("static") or {}` (not `.get("static", {})`) so a bare
    # `static:` in YAML (parses to `None`) doesn't raise `TypeError` on the
    # `.update(None)` below. Same for `defaults`.
    static.update(settings.get("static") or {})

    defaults = {
        key.removesuffix("_default"): value
        for key, value in settings.items()
        if key.endswith("_default")
    }
    defaults.update(settings.get("defaults") or {})

    if not static and not defaults:
        return records

    for record in records:
        # Preserve aliases within a row without sharing them with other rows.
        memo: dict[int, Any] = {}
        for key, value in static.items():
            record[key] = _copy_record_value(value, memo)
        for key, value in defaults.items():
            current = record.get(key)
            # Keep numeric zeros while retaining the fallback for other empty values.
            if not current and type(current) not in (int, float):
                record[key] = _copy_record_value(value, memo)
    return records
