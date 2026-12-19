"""Common post-processing for parsers that produce record dictionaries."""

from copy import deepcopy
from typing import Any


def apply_static_and_defaults(
    records: list[dict[str, Any]], settings: dict[str, Any]
) -> list[dict[str, Any]]:
    """Apply declarative static values and fallbacks to each extracted record.

    ``static`` and ``defaults`` are the preferred mapping forms.  The
    ``static_<field>`` and ``<field>_default`` aliases are retained for
    templates that predate the field-based lines parser. Apply static values
    first, then fill absent or empty values from defaults. Each record gets
    independent copies of assigned list and dictionary values.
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
        for key, value in static.items():
            record[key] = deepcopy(value) if isinstance(value, (list, dict)) else value
        for key, value in defaults.items():
            current = record.get(key)
            # Keep numeric zeros while retaining the fallback for other empty values.
            if not current and type(current) not in (int, float):
                record[key] = (
                    deepcopy(value) if isinstance(value, (list, dict)) else value
                )
    return records
