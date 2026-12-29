"""Plugin to extract tables from an invoice."""

from logging import getLogger
from typing import TYPE_CHECKING
from typing import Any

from ...exceptions import TemplateSyntaxError
from .. import _regex
from ..utils import _apply_grouping


if TYPE_CHECKING:
    from ..invoice_template import InvoiceTemplate


logger = getLogger(__name__)

DEFAULT_OPTIONS = {"field_separator": r"\s+", "line_separator": r"\n"}


def extract(
    self: "InvoiceTemplate",
    content: str,
    output: dict[str, Any],
    invoice_file: str | None = None,
) -> dict[str, Any] | None:
    """Try to extract tables from an invoice.

    Args:
        self (InvoiceTemplate): The current instance of the class.  # noqa: DOC103
        content (str): The content of the invoice.
        output (dict[str, Any]): The updated output dictionary with extracted
                                    data or None if parsing fails.
        invoice_file (str | None): Unused; accepted for plugin-interface
            compatibility (path-based plugins such as camelot need it).

    Returns:
        list[Any] | None: The extracted data as a list of dictionaries, or None if table parsing fails.
                                Each dictionary represents a row in the table.
    """
    for i, table in enumerate(self["tables"]):
        logger.debug("Testing Rules set #%s", i)

        # Extract and validate settings
        table = _extract_and_validate_settings(self, table)
        if table is None:
            continue

        # Extract table body
        table_body = _extract_table_body(content, table)
        if table_body is None:
            continue

        # Process table lines
        table_data = _process_table_lines(self, table, table_body)
        if table_data is None:
            continue

        # Apply grouping to individual fields within table_data
        for field, field_settings in table.get("fields", {}).items():
            if "group" in field_settings and field in table_data:
                # A single matching row is stored as a scalar, not a list.
                values = table_data[field]
                if not isinstance(values, list):
                    values = [values]
                grouped_value = _apply_grouping(field_settings, values)
                if grouped_value is not None:
                    table_data[field] = grouped_value

        output.update(table_data)

    return output


def _extract_and_validate_settings(
    self: "InvoiceTemplate",
    table: dict[str, Any],
) -> dict[str, Any] | None:
    """Extract and validate table settings.

    Args:
        self (InvoiceTemplate): The current instance of the class.  # noqa: DOC103
        table (dict[str, Any]): A dictionary containing the table settings.

    Returns:
        dict[str, Any] | None: The validated table settings, or None if
                                   validation fails.
    """
    plugin_settings = DEFAULT_OPTIONS.copy()
    plugin_settings.update(table)
    table = plugin_settings

    for key in ("start", "end", "body"):
        if key not in table:
            raise TemplateSyntaxError(
                f"`tables` plugin: missing required `{key}` regex",
                self.get("template_name"),
            )
    return table


def _extract_table_body(content: str, table: dict[str, Any]) -> str | None:
    """Extract the table body from the content.

    Args:
        content (str): The content of the invoice.
        table (dict[str, Any]): The validated table settings.

    Returns:
        str | None: The extracted table body, or None if start is not found
                       or end is not found after it.
    """
    start = _regex.search(table["start"], content)
    if not start:
        logger.debug("Failed to find the start of the table")
        return None

    # The end text may also appear above the table, so search from the start match on.
    end = _regex.search(table["end"], content, pos=start.end())
    if not end:
        logger.debug("Failed to find the end of the table")
        return None

    table_body = content[start.end() : end.start()]
    logger.debug("START table body content ========================\n%s", table_body)
    logger.debug("END table body content ==========================")
    return table_body


def _process_table_lines(
    self: "InvoiceTemplate",
    table: dict[str, Any],
    table_body: str,
) -> dict[str, Any] | None:
    """Process the lines within the table body.

    Args:
        self (InvoiceTemplate): The current instance of the class.  # noqa: DOC103
        table (dict[str, Any]): The validated table settings.
        table_body (str): The extracted table body.

    Returns:
        list[dict[str, Any]]: A list of dictionaries, where each dictionary
                              represents a row in the table.
    """
    types = table.get("types", {})
    no_match_found = True
    line_output: dict[str, Any] = {}
    for line in _regex.split(table["line_separator"], table_body):
        if not line.strip("").strip("\n") or line.isspace():
            continue

        # Correct the function call and return logic
        if not _process_table_line(self, table, line, types, line_output):
            return None  # Return None immediately if line parsing fails
        no_match_found = (
            False  # Update no_match_found only if line processing is successful
        )

    if no_match_found:
        logger.debug(
            "\033[1;43mWarning\033[0m regex=\033[91m*%s*\033[0m doesn't match anything!",
            table["body"],
        )

    return line_output


def _process_table_line(  # noqa: C901
    self: "InvoiceTemplate",
    table: dict[str, Any],
    line: str,
    types: dict[str, Any],
    output: dict[str, Any],
) -> bool:
    """Process a single line within the table body.

    Args:
        self (InvoiceTemplate): The current instance of the class.
        table (dict[str, Any]): The validated table settings.
        line (str): A single line from the table body.
        types (dict[str, Any]): A dictionary of type coercion rules.
        output (dict[str, Any]): A dictionary to store the extracted data.

    Returns:
        bool: True if processing is successful, False if date parsing fails.
    """
    match = _regex.search(table["body"], line)
    if match:
        for field, value in match.groupdict().items():
            logger.debug(
                (
                    "field=\033[1m\033[93m%s\033[0m |"
                    "regex=\033[36m%s\033[0m | "
                    "matches=\033[1m\033[92m['%s']\033[0m"
                ),
                field,
                match.re.pattern,
                value,
            )

            # An optional group that is absent from this row is None: there is
            # nothing to parse, and it has to stay to keep the columns aligned.
            if field.startswith("date") or field.endswith("date"):
                if value is not None:
                    value = self.parse_date(value)
                    if not value:
                        logger.error("Date parsing failed on date *%s*", value)
                        return False
            elif field.startswith("amount"):
                if value is not None:
                    value = self.parse_number(value)
            elif field in types:
                value = self.coerce_type(value, types[field])
            elif table.get("fields"):
                # Writing templates is hard, so we also accept a nested form
                # (in case someone mixes up the syntax), e.g.:
                #     fields: {example_field: {"type": float, "group": sum}}
                field_set = table["fields"].get(field, {})
                if "type" in field_set:
                    value = self.coerce_type(value, field_set.get("type"))

            if field in output:
                # Ensure output[field] is a list before appending
                if not isinstance(output[field], list):
                    output[field] = [output[field]]
                output[field].append(value)
            else:
                output[field] = value
        # Return True if a match is found and processed successfully
        return True
    logger.debug("The following line doesn't match anything:\n*%s*", line)
    # Return True to continue processing even if a line doesn't match
    return True
