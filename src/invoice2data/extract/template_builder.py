"""Deterministic template drafting for the CLI builder (AUTH-3).

Turns the AUTH candidates/suggestions into a first-draft invoice2data template
(issuer + keywords + field regexes) without any AI. The CLI builder
(``invoice2data --new-template``) presents this draft for confirmation; the
AI-assisted mode swaps this for :func:`ai.template_generator.generate_template`.
"""

import re
from typing import Any

import yaml

from .candidates import MONTH_NAME_DATE_PATTERNS
from .candidates import Candidate
from .candidates import find_candidates
from .candidates import in_table_row
from .labels import LabeledMatch
from .labels import find_labeled_fields
from .suggestions import suggest_fields


#: Capture pattern per candidate kind, used to build a field's value group.
#: These are TIGHT patterns applied at *extraction* time -- when the suggested
#: template is later run against a fresh PDF the label alone isn't enough to
#: anchor a value, so an overly loose pattern (``[A-Z0-9]+`` for BIC/VAT)
#: would grab any adjacent alphanumeric blob. The shapes here mirror the
#: strict validators in ``validators.py`` so a suggestion produces a regex
#: that will only re-match a properly shaped identifier.
_VALUE_PATTERNS = {
    "date": r"\d[\d/.\-]+\d",
    "amount": r"[\d.,]+",
    # Contiguous or space-grouped IBAN body -- capture then strip in-app.
    "iban": r"[A-Z]{2}\d{2}(?:[ \-]?[A-Z0-9]){11,30}",
    # VAT: 2-letter country + 8-14 alphanumerics. Country slot MUST be alpha.
    "vat": r"[A-Z]{2}[A-Z0-9]{8,14}",
    # BIC / SWIFT (ISO 9362): 8 or 11 chars, first 6 letters, then 2 alnum,
    # optionally 3 more (branch).
    "bic": r"[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?",
}

#: An amount with a decimal comma, optionally grouped by dots or single spaces.
#: What follows must not continue the number: the first comma in ``1,00,000.00``
#: is a thousands separator.
_COMMA_AMOUNT = r"(?:\d{1,3}(?: \d{3})+|[\d.]+),\d{2}(?![.,]?\d)"


def _has_decimal_comma(text: str, amount: Candidate) -> bool:
    """Tell whether an amount is printed with a decimal comma.

    Args:
        text (str): The full document text.
        amount (Candidate): The amount candidate to look at.

    Returns:
        bool: True for ``1.234,56``, False for ``1,234.56``.
    """
    value = re.sub(r"[\s'\u2019]", " ", amount.value)
    return re.match(_COMMA_AMOUNT, value + text[amount.end :]) is not None


def _value_pattern(text: str, candidate: Candidate) -> str:
    """Return the pattern for a candidate's value, with the sample's group sign.

    Args:
        text (str): The full document text.
        candidate (Candidate): The candidate whose value to capture.

    Returns:
        str: The pattern of the candidate's kind. An amount grouped by apostrophes
            or spaces, such as ``1'234.56``, gets one that accepts these groups.
    """
    pattern = _VALUE_PATTERNS.get(candidate.kind, r"\S+")
    if candidate.kind != "amount":
        return pattern
    if re.search(r"['\u2019]", candidate.value):
        return r"[\d.,'\u2019]+"
    # Escaped, because a no-break space looks like an ordinary one in the YAML file.
    if re.search(r"[\xa0\u202f]", candidate.value):
        return rf"\d{{1,3}}(?:[\xa0\u202f]\d{{3}})+[.,]\d{{2}}|{pattern}"
    # With a decimal comma, _COMMA_AMOUNT already accepts ordinary spaces.
    space_grouped = r"\d{1,3}(?: \d{3})+\.\d{2}"
    if re.fullmatch(space_grouped, candidate.value) and not in_table_row(
        text, candidate.end
    ):
        return rf"{space_grouped}|{pattern}"
    return pattern


def decimal_options(text: str, amount: Candidate | None) -> dict[str, Any]:
    """Return the template ``options`` needed to read the sample's amount.

    Args:
        text (str): The full document text.
        amount (Candidate | None): The amount chosen as total, if any.

    Returns:
        dict[str, Any]: An ``options`` entry that sets the decimal comma, or an
            empty dict when the default decimal point applies.
    """
    if amount is None or not _has_decimal_comma(text, amount):
        return {}
    return {"options": {"decimal_separator": ","}}


def field_regex_from_candidate(text: str, candidate: Candidate) -> str:
    r"""Build a field regex anchored on the label preceding a candidate value.

    Uses the text before the value on its line as a literal anchor (with flexible
    whitespace) plus a typed capture group, e.g. ``Date:\s*(\d[\d/.\-]+\d)``
    for a numeric date. Dates with a month name keep the sample's word order.

    Args:
        text (str): The full document text.
        candidate (Candidate): The candidate whose value to capture.

    Returns:
        str: A regex with one capturing group around the value.
    """
    line_start = text.rfind("\n", 0, candidate.start) + 1
    prefix = text[line_start : candidate.start].strip()
    value_pattern = _value_pattern(text, candidate)
    if candidate.kind == "amount" and _has_decimal_comma(text, candidate):
        value_pattern = rf"{_COMMA_AMOUNT}|{value_pattern}"
    elif candidate.kind == "date":
        for pattern in MONTH_NAME_DATE_PATTERNS:
            if re.fullmatch(pattern, candidate.value):
                value_pattern = pattern
                break
    if prefix:
        return rf"{_anchor(prefix)}\s*({value_pattern})"
    return rf"({value_pattern})"


def _anchor(literal: str) -> str:
    r"""Turn a label/prefix into a whitespace-flexible literal regex anchor.

    Each non-space token is escaped and joined with ``\s+`` so the anchor still
    matches when the document re-flows the spacing. (Escaping the whole string
    first would mangle multi-word labels, since ``re.escape`` escapes spaces.)

    Args:
        literal (str): The label or line-prefix text from the document.

    Returns:
        str: A regex fragment matching the label with flexible whitespace.
    """
    return r"\s+".join(re.escape(part) for part in literal.split())


def _labeled_regex(match: LabeledMatch) -> str:
    r"""Build a field regex anchored on a known label.

    e.g. a ``BTW: NL123…`` match becomes ``BTW\s*[:.#=\-]?\s*([A-Z]{2}…)``.

    Args:
        match (LabeledMatch): The labeled value found in the document.

    Returns:
        str: A regex with one capturing group around the value.
    """
    return rf"{_anchor(match.label)}\s*[:.#=\-]?\s*({match.value_pattern})"


def _labeled_field(match: LabeledMatch) -> str | dict[str, Any]:
    """Build a template field from a labeled match.

    A plain regex string when no cleanup is needed; otherwise a field dict with a
    ``replace`` so the captured value is sanitised (dots in a VAT id, a place name
    after a CoC number) before use.

    Args:
        match (LabeledMatch): The labeled value found in the document.

    Returns:
        str | dict[str, Any]: A regex string, or a ``{parser, regex, replace}`` dict.
    """
    regex = _labeled_regex(match)
    if not match.cleanup:
        return regex
    return {
        "parser": "regex",
        "regex": regex,
        "replace": [list(pair) for pair in match.cleanup],
    }


def field_regex(spec: str | dict[str, Any]) -> str:
    """Return the regex of a field spec (a bare string or a field dict).

    Args:
        spec (str | dict[str, Any]): A template field value.

    Returns:
        str: The field's regex pattern.
    """
    return spec["regex"] if isinstance(spec, dict) else spec


def set_field_regex(spec: str | dict[str, Any], regex: str) -> str | dict[str, Any]:
    """Return ``spec`` with its regex replaced (keeping any cleanup/replace).

    Args:
        spec (str | dict[str, Any]): The existing field spec.
        regex (str): The new regex pattern.

    Returns:
        str | dict[str, Any]: The updated spec (same shape as the input).
    """
    if isinstance(spec, dict):
        return {**spec, "regex": regex}
    return regex


def preview_field(spec: str | dict[str, Any], text: str) -> str | None:
    """Return what a field spec captures from ``text``, after any cleanup.

    Args:
        spec (str | dict[str, Any]): A template field value (regex or dict).
        text (str): The sample text to match against.

    Returns:
        str | None: The captured (and ``replace``-cleaned) value, or None if the
            regex does not match.
    """
    match = re.search(field_regex(spec), text)
    if match is None:
        return None
    value = match.group(1) if match.groups() else match.group(0)
    if isinstance(spec, dict):
        for pattern, replacement in spec.get("replace", []):
            value = re.sub(pattern, replacement, value)
    return value


def _guess_issuer(text: str) -> str:
    """Guess the issuer from the first non-empty line of text.

    Args:
        text (str): The document text.

    Returns:
        str: The first non-empty trimmed line, or an empty string.
    """
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def suggested_template(text: str) -> dict[str, Any]:
    """Draft a template from a sample's deterministic candidates (no AI).

    Args:
        text (str): The sample document's extracted text.

    Returns:
        dict[str, Any]: A template dict with ``issuer``, ``keywords`` and
            ``fields`` (canonical field name -> regex), plus ``options`` when
            the amount has a decimal comma.
    """
    suggestions = suggest_fields(find_candidates(text))
    fields: dict[str, Any] = {
        field: field_regex_from_candidate(text, candidate)
        for field, candidate in suggestions.items()
    }
    # Labels give a better field than a bare value pattern: they anchor the regex
    # and add cleanup (dots in a VAT id, a place after a CoC number), and they
    # identify label-only fields (partner_coc, invoice_number). Prefer them --
    # except for date/amount, where the candidate heuristics (earliest date,
    # largest amount) pick better among several values.
    keep_value_based = {"date", "amount"}
    for field, match in find_labeled_fields(text).items():
        if field in keep_value_based and field in fields:
            continue
        fields[field] = _labeled_field(match)
    issuer = _guess_issuer(text)
    # Match the sampled name literally and keep ordinary spaces readable in YAML.
    keyword = re.escape(issuer).replace(r"\ ", " ")
    return {
        "issuer": issuer,
        "keywords": [keyword] if keyword else [],
        "fields": fields,
        **decimal_options(text, suggestions.get("amount")),
    }


def to_yaml(template: dict[str, Any]) -> str:
    """Serialise a template dict to YAML for writing to a ``.yml`` file.

    Args:
        template (dict[str, Any]): The template to serialise.

    Returns:
        str: The YAML document.
    """
    dumped: str = yaml.safe_dump(
        template, sort_keys=False, allow_unicode=True, default_flow_style=False
    )
    return dumped
