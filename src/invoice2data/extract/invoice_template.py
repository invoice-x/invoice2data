"""This module abstracts templates for invoice providers.

Templates are initially read from .yml files and then kept as class.
"""

import unicodedata
from collections import OrderedDict as OrderedDictType
from copy import deepcopy
from decimal import ROUND_HALF_UP
from decimal import Decimal
from logging import DEBUG
from logging import getLogger
from pprint import pformat
from typing import Any

from ..exceptions import RegexTimeoutError
from ..exceptions import RequiredFieldsMissingError
from ..exceptions import TemplateSyntaxError
from ..input import extract_text
from ..input import supports_area
from . import _dates
from . import _regex
from . import parsers
from . import schema
from . import unece_uom
from . import validators
from .plugins import camelot
from .plugins import lines
from .plugins import tables


logger = getLogger(__name__)

#: Dedicated logger for the optimized_str dump, so `--debug-optimized-str` can show
#: just that (without the rest of the debug noise) by raising this logger alone.
optimized_str_logger = getLogger("invoice2data.optimized_str")


def _keyword_matches(keyword: str, text: str) -> bool:
    r"""Return whether ``keyword`` matches ``text`` as a regex (issue #742).

    The tutorial has always documented ``keywords`` / ``exclude_keywords`` as
    regex patterns (e.g. ``Company\s+(US|UK)``, ``(?i)Accor``), but the code
    was doing a plain ``in`` substring test -- so ~16 bundled templates that
    already used regex syntax silently under-matched. Use :func:`regex.search`
    to honour the documented contract.

    Falls back to a plain substring check when the pattern does not compile
    as valid regex, so an existing simple-string keyword containing a stray
    metacharacter (``Company (Ltd)``) keeps matching literally instead of
    breaking. The fallback is DEBUG-logged so a template author can spot it
    when investigating why their pattern didn't match. A keyword that hits the
    regex time limit (ReDoS) is logged and treated as not matching.
    """
    try:
        return _regex.search(keyword, text) is not None
    except RegexTimeoutError as exc:
        logger.warning("keyword %r treated as no match: %s", keyword, exc)
        return False
    except _regex.error as exc:
        logger.debug(
            "keyword %r is not a valid regex (%s); falling back to substring match",
            keyword,
            exc,
        )
        return keyword in text


OPTIONS_DEFAULT = {
    "remove_whitespace": False,
    "remove_accents": False,
    "lowercase": False,
    "currency": "EUR",
    "date_formats": [],
    "languages": [],
    "decimal_separator": ".",
    "replace": [],  # example: see templates/fr/fr.free.mobile.yml
}

PARSERS_MAPPING = {
    "lines": parsers.lines,
    "regex": parsers.regex,
    "static": parsers.static,
}

PLUGIN_MAPPING = {"lines": lines, "tables": tables, "camelot": camelot}


class InvoiceTemplate(OrderedDictType[str, Any]):
    """Represents single template files that live as .yml files on the disk.

    Methods:
      prepare_input(extracted_str)
          Input raw string
          and perform transformations, as set in the template file.
      matches_input(extracted_str)
          Check if the string matches keywords set in the template file.
      parse_number(value)
          Parse number, remove decimal separator and add other options.
      parse_date(value)
          Parse date and return the date after parsing.
      coerce_type(value, target_type)
          Change the type of values.
      extract(optimized_str)
          Given a template file and a string, extract matching data fields.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        # Merge template-specific options with defaults
        self.options: dict[str, Any] = deepcopy(OPTIONS_DEFAULT)

        if "options" in self:
            self.options.update(self["options"])

        languages = self.options.get("languages", [])

        if not isinstance(languages, list):
            languages = [languages]

        for lang in self.options.get("languages", []):
            if len(lang) != 2:
                raise AssertionError(
                    "Error in Template %s lang code must have 2 letters"
                    % self["template_name"]
                )

        # Set issuer, if it doesn't exist.
        if "issuer" not in self.keys():
            self["issuer"] = self["keywords"][0]

    def prepare_input(self, extracted_str: str) -> str:
        """Input raw string and do transformations, as set in template file."""
        # Remove whitespace
        if self.options["remove_whitespace"]:
            optimized_str = _regex.sub(" +", "", extracted_str)
        else:
            optimized_str = extracted_str

        # Remove accents
        if self.options["remove_accents"]:
            optimized_str = _regex.sub(
                "[\u0300-\u0362]", "", unicodedata.normalize("NFKD", optimized_str)
            )

        # Convert to lower case
        if self.options["lowercase"]:
            optimized_str = optimized_str.lower()

        if not isinstance(self.options.get("replace", []), list):
            self.options["replace"] = [self.options["replace"]]

        # Specific replace
        for replace in self.options.get("replace", []):
            if len(replace) != 2:
                raise TemplateSyntaxError(
                    "A `replace` entry must be a [pattern, repl] pair "
                    f"(got {len(replace)} elements)",
                    self.get("template_name"),
                )
            optimized_str = _regex.sub(replace[0], replace[1], optimized_str)

        return optimized_str

    def matches_input(self, extracted_str: str) -> bool:
        """Check if the extracted string matches the template keywords.

        ``keywords`` and ``exclude_keywords`` are matched as **regex patterns**
        (the documented long-standing contract in the tutorial). A keyword is
        considered found when :func:`regex.search` returns a match anywhere in
        the extracted text. Any keyword that does not compile as a valid regex
        falls back to a plain substring check, so simple string keywords like
        ``"ACME"`` continue to work unchanged.

        Args:
            extracted_str (str): The extracted text from the invoice.

        Returns:
            bool: True if the extracted string matches the template keywords,
                False otherwise.
        """
        if all(_keyword_matches(k, extracted_str) for k in self["keywords"]):
            # All keywords found
            if self["exclude_keywords"] and any(
                _keyword_matches(k, extracted_str) for k in self["exclude_keywords"]
            ):
                # At least one exclude_keyword found
                logger.debug(
                    "Template: %s | Keywords matched. Exclude keyword found!",
                    self["template_name"],
                )
                return False
            # No exclude_keywords or none found, template is good
            logger.debug(
                "Template: %s | Keywords matched. No exclude keywords found.",
                self["template_name"],
            )
            return True
        logger.debug(
            "Template: %s | Failed to match all keywords.", self["template_name"]
        )
        return False

    def parse_number(self, value: str) -> float:
        """Parses a number from a string.

        This function parses a numerical value from a string, handling
        different decimal separators and thousands separators based on locale.

        Args:
            value (str): The string containing the number to be parsed.

        Returns:
            float: The parsed numerical value.

        Raises:
            TypeError: If ``value`` is not a string (internal invariant).
            TemplateSyntaxError: If ``options.decimal_separator`` is not a
                string, or the decimal separator appears more than once in
                ``value``.
        """
        if not isinstance(value, str):
            # Internal invariant: parsers upstream always hand us a string;
            # keep as a runtime TypeError (not asserting on hot path).
            raise TypeError(f"parse_number expected str, got {type(value).__name__}")
        # Early exit if no thousands separator or custom decimal separator is present
        if not _regex.search(r"[,.'\u2019\s]", value):
            return float(value)

        if not isinstance(self.options["decimal_separator"], str):
            raise TemplateSyntaxError(
                "`options.decimal_separator` must be a string",
                self.get("template_name"),
            )
        if value.count(self.options["decimal_separator"]) >= 2:
            raise TemplateSyntaxError(
                "Decimal separator cannot appear more than once in a value",
                self.get("template_name"),
            )

        # Determine the thousands separator based on the decimal separator
        thousands_separator = "," if self.options["decimal_separator"] == "." else "."

        # Remove all possible thousands separators
        amount_no_thousand_sep = _regex.sub(
            r"[\s'\u2019]", "", value.replace(thousands_separator, "")
        )

        # Replace the decimal separator with a dot
        return float(
            amount_no_thousand_sep.replace(str(self.options["decimal_separator"]), ".")
        )

    def parse_date(self, value: str) -> Any:
        """Parses date and returns date after parsing."""
        res = _dates.parse_date(
            value,
            tuple(self.options["date_formats"] or ()),
            tuple(self.options["languages"] or ()),
        )
        logger.debug("result of date parsing=%s", res)
        return res

    def coerce_type(self, value: str, target_type: str) -> Any:
        """Coerces a value to the specified target type.

        Args:
            value (str): The value to be coerced.
            target_type (str): The target type to which the value should be coerced.
                                  Valid values: 'int', 'float', 'date', 'iban'.

        Returns:
            Any: The coerced value. For ``iban`` this is the compact,
                upper-cased IBAN, or None when it fails the length or
                ISO 13616 mod-97 check.

        Raises:
            TemplateSyntaxError: If ``target_type`` is not one of the supported
                values.
        """
        if target_type == "int":
            if not value:
                return 0
            return int(self.parse_number(value))
        if target_type == "float":
            if not value:
                return 0.0
            return float(self.parse_number(value))
        if target_type == "date" or target_type == "datetime":
            return self.parse_date(value)
        if target_type == "iban":
            iban = _regex.sub(r"[\s\-]+", "", value).upper()
            if validators.validate_iban(iban):
                return iban
            logger.warning("Dropping invalid IBAN %r (length or mod-97 check)", value)
            return None
        raise TemplateSyntaxError(
            f"Unknown field type {target_type!r}; expected int/float/date/datetime/iban",
            self.get("template_name"),
        )

    def extract(
        self, optimized_str: str, invoice_file: str, input_module: Any
    ) -> dict[str, Any]:
        """Extracts data from the optimized string using the template.

        Args:
            optimized_str (str): The optimized string.
            invoice_file (str): The path to the invoice file.
            input_module (Any): The input module used.

        Returns:
            dict[str, Any]: The extracted data.

        """
        output = _initialize_output_and_log(self, optimized_str)

        for k, v in self["fields"].items():
            if isinstance(v, dict):
                parser_settings = dict(v)
                # A modern field is a text selector in its own right. Keep
                # ``pages`` out of parser settings: it controls input text,
                # rather than the regex/lines parser's behaviour.
                pages = parser_settings.pop("pages", self.get("pages"))
                optimized_str_for_parser = _handle_area(
                    self,
                    parser_settings,
                    input_module,
                    invoice_file,
                    optimized_str,
                    pages,
                )

                if "parser" in parser_settings:
                    _handle_parser(
                        self, k, parser_settings, optimized_str_for_parser, output
                    )

            elif k.startswith("static_"):
                logger.debug("field=%s | static value=%s", k, v)
                output[k.replace("static_", "")] = v

            else:
                _handle_legacy_syntax(self, k, v, optimized_str, output)
        # Fall back to the template's `options.currency` only when no field
        # extracted a currency. Prior versions unconditionally overwrote the
        # captured value with the option (default "EUR"), silently defeating
        # dynamic currency extraction; use setdefault to preserve it.
        output.setdefault("currency", self.options["currency"])

        # Run plugins (invoice_file is needed by path-based plugins like camelot):
        for plugin_keyword, plugin_func in PLUGIN_MAPPING.items():
            if plugin_keyword in self.keys():
                plugin_func.extract(self, optimized_str, output, invoice_file)
        # Normalise line/tax_line field names to the canonical vocabulary before
        # any computation/validation runs on them. Then derive `unece_code` from
        # captured `uom` literals so the OCA Odoo importer can map it straight.
        schema.normalize_line_fields(output)
        unece_uom.normalize_lines_uom(output)
        _apply_tax_to_lines(output)
        _compute_line_tax(output)
        _validate_tax_total(output, self["template_name"])
        _validate_fields(self, output)
        return _check_required_fields(self, output)


def _initialize_output_and_log(
    self: InvoiceTemplate, optimized_str: str
) -> dict[str, Any]:
    """Initialize the output dictionary and log debug information."""
    optimized_str_logger.debug(
        "START optimized_str ========================\n%s", optimized_str
    )
    optimized_str_logger.debug("END optimized_str ==========================")
    logger.debug(
        "Date parsing: languages=%s date_formats=%s",
        self.options["languages"],
        self.options["date_formats"],
    )
    logger.debug(
        "Float parsing: decimal separator=[%s]", self.options["decimal_separator"]
    )
    logger.debug("keywords=%s", self["keywords"])
    logger.debug(self.options)

    output = {}
    output["issuer"] = self["issuer"]
    # Expose which template matched, for downstream tooling (issue #618).
    output["template_name"] = self.get("template_name", "")
    return output


def _handle_area(
    self: InvoiceTemplate,
    v: dict[str, Any],
    input_module: Any,
    invoice_file: str,
    optimized_str: str,
    pages: Any = None,
) -> str:
    """Select a field's optional page range and/or physical area."""
    if "area" in v and supports_area(input_module):
        logger.debug(f"Area was specified with parameters {v['area']}")
        optimized_str_area: str = extract_text(
            input_module, invoice_file, v["area"], pages=pages
        )
        logger.debug(
            "START pdftotext area result ===========================\n%s",
            optimized_str_area,
        )
        logger.debug("END pdftotext area result =============================")
        return optimized_str_area
    if pages is not None:
        return extract_text(input_module, invoice_file, pages=pages)
    return optimized_str


def _handle_parser(
    self: InvoiceTemplate,
    k: str,
    v: dict[str, Any],
    optimized_str_for_parser: str,
    output: dict[str, Any],
) -> None:
    """Handle parsing using different parsers."""
    if v["parser"] in PARSERS_MAPPING:
        parser = PARSERS_MAPPING[v["parser"]]
        value = parser.parse(self, k, v, optimized_str_for_parser)
        if value or value == 0.0:
            output[k] = value
        else:
            logger.warning("Failed to parse field %s with parser %s", k, v["parser"])
    else:
        logger.error("Field %s has unknown parser %s set", k, v["parser"])


def _handle_legacy_syntax(
    self: InvoiceTemplate, k: str, v: Any, optimized_str: str, output: dict[str, Any]
) -> None:
    """Handle legacy syntax for backward compatibility."""
    result = None
    if k.startswith("sum_amount") and type(v) is list:
        k = k[4:]
        result = parsers.regex.parse(
            self, k, {"regex": v, "type": "float", "group": "sum"}, optimized_str, True
        )
    elif k.startswith("date") or k.endswith("date"):
        result = parsers.regex.parse(
            self, k, {"regex": v, "type": "date"}, optimized_str, True
        )
    elif k.startswith("amount"):
        result = parsers.regex.parse(
            self, k, {"regex": v, "type": "float"}, optimized_str, True
        )
    else:
        result = parsers.regex.parse(self, k, {"regex": v}, optimized_str, True)

    if result or result == 0.0:
        output[k] = result
    else:
        logger.warning("regexp for field %s didn't match", k)


def _to_float(value: Any) -> float | None:
    """Return ``value`` as a float, or ``None`` when it cannot be converted.

    Args:
        value (Any): The value to convert (already type-coerced in most templates).

    Returns:
        float | None: The float value, or ``None`` when conversion fails.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _tax_amount(subtotal: float, percent: float) -> float:
    """Return the tax on ``subtotal``, rounded to cents with half a cent going up.

    Floats can't hold most of these amounts exactly, so ``round()`` turns the 0.105
    of 21% on 0.50 into 0.10. Tax rules want 0.11.

    Args:
        subtotal (float): The amount excluding tax.
        percent (float): The tax rate, e.g. ``21.0``.

    Returns:
        float: The tax amount.
    """
    tax = Decimal(str(subtotal)) * Decimal(str(percent)) / 100
    return float(tax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _set_line_rate(line: dict[str, Any], percent: Any) -> None:
    """Set ``line_tax_percent`` on a line and compute its ``line_tax_amount``.

    The amount is only computed when a ``price_subtotal`` is present and no
    ``line_tax_amount`` was extracted.

    Args:
        line (dict[str, Any]): A single product line, modified in place.
        percent (Any): The tax rate to apply.
    """
    line["line_tax_percent"] = percent
    if "line_tax_amount" not in line and "price_subtotal" in line:
        subtotal = _to_float(line["price_subtotal"])
        rate = _to_float(percent)
        if subtotal is not None and rate is not None:
            line["line_tax_amount"] = _tax_amount(subtotal, rate)


def _single_active_rate(tax_lines: list[Any]) -> Any:
    """Return the sole non-zero tax rate in a summary, or ``None`` if ambiguous.

    A row counts as "active" when its ``line_tax_percent`` is non-zero and it has
    a non-zero ``price_subtotal`` or ``line_tax_amount`` (goods were taxed at that
    rate). A nonzero subtotal at 0% also rules out a blanket rate because
    some goods are exempt. A row with amounts but no readable rate also
    makes the rate ambiguous. Empty summary rows do not affect the decision.

    Args:
        tax_lines (list[Any]): The ``tax_lines`` summary rows.

    Returns:
        Any: The single applicable rate, or ``None`` when it cannot be inferred.
    """
    rates: dict[float, Any] = {}
    for row in tax_lines:
        if not isinstance(row, dict):
            continue
        subtotal = _to_float(row.get("price_subtotal")) or 0.0
        amount = _to_float(row.get("line_tax_amount")) or 0.0
        if not (subtotal or amount):
            continue
        percent = _to_float(row.get("line_tax_percent"))
        if percent is None:
            return None
        if percent == 0:
            if subtotal:
                return None
            continue
        rates[percent] = row["line_tax_percent"]
    if len(rates) == 1:
        return next(iter(rates.values()))
    return None


def _apply_tax_to_lines(output: dict[str, Any]) -> None:
    """Apply the tax-summary rate onto product lines (issue #535).

    Two strategies, both non-destructive (existing line values are kept):

    1. **By code** — when product ``lines`` carry a ``line_tax_code`` (e.g. a
       receipt's "BTW type" column) and the ``tax_lines`` summary maps that code
       to a ``line_tax_percent``, copy the rate onto each matching line.
    2. **Single rate** — when the summary has exactly one active (non-zero) tax
       rate and no goods at 0%, apply it to uncoded lines that lack a rate.

    In both cases ``line_tax_amount`` is computed from ``price_subtotal`` when
    available.

    Args:
        output (dict[str, Any]): The extracted-fields dictionary, modified in place.
    """
    tax_lines = output.get("tax_lines")
    lines = output.get("lines")
    if not isinstance(tax_lines, list) or not isinstance(lines, list):
        return

    rate_by_code = {
        str(row["line_tax_code"]): row["line_tax_percent"]
        for row in tax_lines
        if isinstance(row, dict)
        and row.get("line_tax_code") not in (None, "")
        and "line_tax_percent" in row
    }
    single_rate = _single_active_rate(tax_lines)
    for line in lines:
        if not isinstance(line, dict) or "line_tax_percent" in line:
            continue
        code = line.get("line_tax_code")
        percent = single_rate if code in (None, "") else rate_by_code.get(str(code))
        if percent is not None:
            _set_line_rate(line, percent)


def _compute_line_tax(output: dict[str, Any]) -> None:
    """Fill in a missing ``line_tax_amount`` for ``tax_lines`` rows.

    For each per-rate row in ``tax_lines`` that has ``line_tax_percent`` and
    ``price_subtotal`` but no ``line_tax_amount``, compute it with
    :func:`_tax_amount`. Existing values are never overwritten. (Product
    ``lines`` are left untouched.)

    Args:
        output (dict[str, Any]): The extracted-fields dictionary, modified in place.
    """
    rows = output.get("tax_lines")
    if not isinstance(rows, list):
        return
    for row in rows:
        if not isinstance(row, dict):
            continue
        if (
            "line_tax_amount" not in row
            and "line_tax_percent" in row
            and "price_subtotal" in row
        ):
            try:
                percent = float(row["line_tax_percent"])
                subtotal = float(row["price_subtotal"])
            except (TypeError, ValueError):
                continue
            row["line_tax_amount"] = _tax_amount(subtotal, percent)


def _validate_tax_total(output: dict[str, Any], template_name: str) -> None:
    """Warn if the per-rate tax amounts don't add up to ``amount_tax``.

    Purely advisory (a tolerance-based warning); never raises or alters output.

    Args:
        output (dict[str, Any]): The extracted-fields dictionary.
        template_name (str): Template name, for the log message.
    """
    tax_lines = output.get("tax_lines")
    amount_tax = output.get("amount_tax")
    if not isinstance(tax_lines, list) or not isinstance(amount_tax, int | float):
        return
    amounts = [
        row["line_tax_amount"]
        for row in tax_lines
        if isinstance(row, dict) and isinstance(row.get("line_tax_amount"), int | float)
    ]
    if not amounts:
        return
    total = sum(amounts)
    if abs(total - amount_tax) > 0.02:
        logger.warning(
            "tax_lines total (%.2f) does not match amount_tax (%.2f) in %s",
            total,
            amount_tax,
            template_name,
        )


def _validate_fields(self: InvoiceTemplate, output: dict[str, Any]) -> None:
    """Validate output field names against the canonical schema.

    Quiet by default: only warns when an unrecognized field looks like a typo of
    a canonical name. With the template option ``strict_fields: true`` it raises
    on any unrecognized field (except those listed in ``options.extra_fields``).

    Args:
        self (InvoiceTemplate): The template instance.
        output (dict[str, Any]): The extracted-fields dictionary.

    Raises:
        ValueError: If ``strict_fields`` is set and unrecognized fields remain.
    """
    extra = self.options.get("extra_fields", []) or []
    issues = schema.validate_output(output, extra_fields=extra)
    if not issues:
        return
    if self.options.get("strict_fields", False):
        names = ", ".join(name for name, _ in issues)
        raise ValueError(
            f"Unrecognized fields in template {self['template_name']}: {names}"
        )
    for name, suggestion in issues:
        if suggestion:
            logger.warning(
                "Field '%s' is not a recognized field; did you mean '%s'? (%s)",
                name,
                suggestion,
                self["template_name"],
            )
        else:
            logger.debug(
                "Field '%s' is not a canonical field (%s)", name, self["template_name"]
            )


def _check_required_fields(
    self: InvoiceTemplate, output: dict[str, Any]
) -> dict[str, Any]:
    """Check if all required fields are present in the output."""
    if "required_fields" not in self.keys():
        required_fields = ["date", "amount", "invoice_number", "issuer"]
    else:
        required_fields = []
        for v in self["required_fields"]:
            required_fields.append(v)

    if set(required_fields).issubset(output.keys()):
        output["desc"] = "Invoice from %s" % (self["issuer"])
        # pformat is expensive; only build it when debug logging is actually on.
        if logger.isEnabledFor(DEBUG):
            logger.debug("\n %s", pformat(output, indent=2))
        return output
    fields = list(set(output.keys()))
    logger.error(
        "Unable to match all required fields. "
        f"The required fields are: {required_fields}. "
        f"Output contains the following fields: {fields}."
    )
    missing = set(required_fields) - set(fields)
    # RequiredFieldsMissingError subclasses ValueError, so the cascade's existing
    # `except ValueError` retry handling is unaffected.
    raise RequiredFieldsMissingError(missing, self.get("template_name"))
