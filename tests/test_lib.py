# Run: python -m unittest tests.test_lib

# Or: python -m unittest discover

# 1. You define your own class derived from unittest.TestCase.
# 2. Then you fill it with functions that start with 'test_'
# 3. You run the tests by placing unittest.main() in your file,
#    usually at the bottom.

# https://docs.python.org/3.10/library/unittest.html#test-cases


import os
import shutil
import unittest
from typing import Any
from unittest import mock

from invoice2data import Invoice2Data
from invoice2data.__main__ import extract_data
from invoice2data.input import ocrmypdf
from invoice2data.input import pdfminer_wrapper
from invoice2data.input import pdfplumber
from invoice2data.input import pdftotext
from invoice2data.input import tesseract
from invoice2data.output import to_csv
from invoice2data.output import to_json
from invoice2data.output import to_xml

from .common import get_sample_files


def have_pdfplumber() -> bool:
    try:
        import pdfplumber  # noqa: F401
    except ImportError:
        return False
    return True


needs_pdfplumber = unittest.skipIf(
    not have_pdfplumber(), reason="requires pdfplumber\n"
)

needs_pdftotext = unittest.skipUnless(
    shutil.which("pdftotext"), reason="pdftotext (poppler) not installed"
)


def _extract_data_for_export() -> list[dict[str, Any]]:
    pdf_files = get_sample_files(".pdf")
    for file in pdf_files:
        if file.endswith("oyo.pdf"):
            return [extract_data(file, [])]
    return []  # Return an empty list if no matching file is found


class TestLIB(unittest.TestCase):
    def test_extract_data(self) -> None:
        pdf_files = get_sample_files(".pdf")
        for file in pdf_files:
            res = extract_data(file, [])
            print(
                res
            )  # Check why logger.info is not working, for the time being using print
            self.assertTrue(isinstance(res, dict), "return is not a dict")

    @needs_pdftotext
    def test_extract_data_pdftotext(self) -> None:
        pdf_files = get_sample_files(".pdf")
        for file in pdf_files:
            try:
                res = extract_data(file, [], pdftotext)
                print(
                    res
                )  # Check why logger.info is not working, for the time being using print
            except ImportError:
                # print("pdftotext module not installed!")
                self.assertTrue(False, "pdftotext is not installed")
            self.assertTrue(type(res) is dict, "return is not a dict")

    def test_output_json(self) -> None:
        dump_dict = _extract_data_for_export()
        print(dump_dict)
        file_path = "invoices-output-for-test.json"
        to_json.write_to_file(dump_dict, file_path)
        self.assertTrue(os.path.exists(file_path), "File not made")
        os.remove(file_path)

    def test_output_xml(self) -> None:
        dump_dict = _extract_data_for_export()
        print(dump_dict)
        file_path = "invoices-output-for-test.xml"
        to_xml.write_to_file(dump_dict, file_path)
        self.assertTrue(os.path.exists(file_path), "File not made")
        os.remove(file_path)

    def test_output_csv(self) -> None:
        dump_dict = _extract_data_for_export()
        print(dump_dict)
        file_path = "invoices-output-for-test.csv"
        to_csv.write_to_file(dump_dict, file_path)
        self.assertTrue(os.path.exists(file_path), "File not made")
        os.remove(file_path)

    def test_extract_data_pdfminer(self) -> None:
        pdf_files = get_sample_files(".pdf")
        for file in pdf_files:
            if file.endswith("NetpresseInvoice.pdf"):
                print("Testing pdfminer with file", file)
                try:
                    res: str | dict[str, Any] = extract_data(
                        file, None, pdfminer_wrapper
                    )
                    print(res)
                except ImportError:
                    self.assertTrue(False, "pdfminer is not installed")
                    self.assertTrue(type(res) is str, "return is not a string")

    @needs_pdfplumber
    def test_extract_data_pdfplumber(self) -> None:
        pdf_files = get_sample_files(".pdf")
        for file in pdf_files:
            if not file.endswith("FlipkartInvoice.pdf"):
                continue
            print("Testing pdfplumber with file", file)
            extract_data(file, [], pdfplumber)

    @needs_pdfplumber
    def test_pdfplumber_to_text_not_empty(self) -> None:
        # Regression: to_text() used to always return "" because it threw away
        # the per-page extraction and re-derived text from a dict that never had
        # a "text" key. Guard against the backend silently going dead again.
        pdf_files = get_sample_files(".pdf")
        for file in pdf_files:
            if not file.endswith("FlipkartInvoice.pdf"):
                continue
            text = pdfplumber.to_text(file)
            self.assertGreater(
                len(text.strip()),
                0,
                f"pdfplumber.to_text returned empty text for {file}",
            )

    @unittest.skipUnless(shutil.which("tesseract"), "tesseract not installed")
    def test_tesseract_for_return(self) -> None:
        png_files = get_sample_files(".png")
        for file in png_files:
            if tesseract.to_text(file) is None:
                self.assertTrue(False, "Tesseract returned None")
            else:
                self.assertTrue(True)

    @needs_pdftotext  # pdfium alone doesn't find the OYO invoice number
    def test_invoice2data_class(self) -> None:
        i2d = Invoice2Data()
        self.assertTrue(len(i2d.templates) > 0, "no built-in templates loaded")
        for file in get_sample_files(".pdf"):
            if file.endswith("oyo.pdf"):
                res = i2d.extract_data(file)
                self.assertEqual(res.get("issuer"), "OYO")

    def test_ocrmypdf_available_unavailable(self) -> None:
        with mock.patch.dict("sys.modules", {"ocrmypdf": None}):
            have = ocrmypdf.ocrmypdf_available()
            print("ocrmypdf should not be available have is %s" % have)
            self.assertFalse(have, "ocrmypdf is NOT installed")

    def test_haveocrmypdf_available(self) -> None:
        with mock.patch.dict("sys.modules", {"ocrmypdf": True}):
            have = ocrmypdf.ocrmypdf_available()
            print("ocrmypdf should be available have is %s" % have)
            self.assertTrue(have, "ocrmypdf is installed")


class TestBackendCascade(unittest.TestCase):
    """Cover the input-backend cascade and template-declared ``input_module``."""

    def test_resolve_readers_default_cascade(self) -> None:
        from invoice2data.__main__ import _resolve_readers
        from invoice2data.input import pdfium

        # Exercise the reader order independently of the host's installed tools.
        for available in ([pdfium, pdftotext], [pdfium], [pdftotext], []):
            with (
                self.subTest(available=available),
                mock.patch(
                    "invoice2data.api.is_available", side_effect=available.__contains__
                ),
            ):
                # With no available readers, the resolver still tries pdftotext.
                expected = available or [pdftotext]
                self.assertEqual(_resolve_readers("x.pdf", None), expected)

    def test_resolve_readers_txt_uses_text_backend(self) -> None:
        from invoice2data.__main__ import _resolve_readers
        from invoice2data.input import text as text_module

        self.assertEqual(_resolve_readers("x.txt", None), [text_module])

    def test_resolve_readers_explicit_overrides_cascade(self) -> None:
        from invoice2data.__main__ import _resolve_readers
        from invoice2data.input import pdfium

        self.assertEqual(_resolve_readers("x.pdf", "pdfium"), [pdfium])
        self.assertEqual(_resolve_readers("x.pdf", pdftotext), [pdftotext])

    def test_preferred_module_honours_template_pin(self) -> None:
        from invoice2data.__main__ import _preferred_module
        from invoice2data.extract.invoice_template import InvoiceTemplate
        from invoice2data.input import pdfium

        tmpl = InvoiceTemplate(
            {
                "template_name": "pinned",
                "keywords": ["x"],
                "exclude_keywords": [],
                "input_module": "pdfium",
            }
        )
        # A different backend matched first -> switch to the pinned one.
        self.assertIs(_preferred_module(tmpl, used=pdftotext), pdfium)
        # Already on the pinned backend -> no switch.
        self.assertIsNone(_preferred_module(tmpl, used=pdfium))

    def test_preferred_module_none_without_pin(self) -> None:
        from invoice2data.__main__ import _preferred_module
        from invoice2data.extract.invoice_template import InvoiceTemplate

        tmpl = InvoiceTemplate(
            {"template_name": "plain", "keywords": ["x"], "exclude_keywords": []}
        )
        self.assertIsNone(_preferred_module(tmpl, used=pdftotext))

    def test_safe_to_text_swallows_backend_errors(self) -> None:
        from invoice2data.__main__ import _safe_to_text

        # A missing file makes the backend raise; the cascade must see "".
        self.assertEqual(_safe_to_text(pdftotext, "/no/such/file.pdf"), "")

    def test_warns_when_fallback_returns_invoice_without_line_items(self) -> None:
        from invoice2data.extract.invoice_template import InvoiceTemplate
        from invoice2data.input import pdfium

        template = InvoiceTemplate(
            {
                "template_name": "synthetic.yml",
                "keywords": ["Example Supplier"],
                "exclude_keywords": [],
                "input_module": "pdftotext",
                "fields": {
                    "invoice_number": r"Invoice (\d+)",
                    "date": r"Date (\d{4}-\d{2}-\d{2})",
                    "amount": r"Total (\d+\.\d{2})",
                    "lines": {
                        "parser": "lines",
                        "start": r"Description {2}Amount",
                        "end": "Total",
                        "line": r"(?P<name>Widget) {2}(?P<price_unit>\d+\.\d{2})",
                    },
                },
                "options": {"currency": "AUD", "date_formats": ["%Y-%m-%d"]},
            }
        )
        invoice_text = (
            "Example Supplier\nInvoice 1001\nDate 2026-11-01\n"
            "Description Amount\nWidget 12.50\nTotal 12.50\n"
        )
        with (
            mock.patch(
                "invoice2data.api.is_available",
                side_effect=lambda module: module is pdfium,
            ),
            mock.patch.object(pdfium, "to_text", return_value=invoice_text),
            self.assertLogs("invoice2data.api", level="WARNING") as logs,
        ):
            result = extract_data("synthetic.pdf", templates=[template])

        self.assertEqual(result["amount"], 12.50)
        self.assertFalse(result.get("lines"))
        self.assertIn(
            "WARNING:invoice2data.api:Returning partial data for 'synthetic.pdf' "
            "using template 'synthetic.yml' because no line items were extracted",
            logs.output,
        )

    def test_tax_rows_do_not_mask_missing_standard_product_lines(self) -> None:
        """A tax summary alone cannot satisfy a template that declares product lines.

        For both modern and legacy declarations, automatic extraction should recover
        the product from the next reader and return it with the invoice tax and total.
        """
        from invoice2data.extract.invoice_template import InvoiceTemplate
        from invoice2data.input import pdfium

        product = {
            "start": "Products",
            "end": "Taxes",
            "line": r"(?P<name>Widget) {2,}(?P<price_subtotal>[\d.]+)",
            "types": {"price_subtotal": "float"},
        }
        first = "Supplier\nInvoice 7\nDate 2026-01-01\nProducts\nWidget 45.00\nTaxes\nVAT 9.00\nTotal 54.00"
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                template = InvoiceTemplate(
                    {
                        "template_name": "supplier.yml",
                        "keywords": ["Supplier"],
                        "exclude_keywords": [],
                        "options": {"date_formats": ["%Y-%m-%d"]},
                        "fields": {
                            "invoice_number": r"Invoice (\d+)",
                            "date": r"Date ([\d-]+)",
                            "amount": r"Total ([\d.]+)",
                            "tax_lines": {
                                "parser": "lines",
                                "start": "Taxes",
                                "end": "Total",
                                "line": r"VAT (?P<amount>[\d.]+)",
                                "types": {"amount": "float"},
                            },
                        },
                    }
                )
                if legacy:
                    template["lines"] = product
                else:
                    template["fields"]["lines"] = {"parser": "lines", **product}
                with (
                    mock.patch(
                        "invoice2data.api._resolve_readers",
                        return_value=[pdfium, pdftotext],
                    ),
                    mock.patch.object(pdfium, "to_text", return_value=first),
                    # Poppler preserves the column gap that the product regex needs.
                    # Both readers can extract the VAT row.
                    mock.patch.object(
                        pdftotext,
                        "to_text",
                        return_value=first.replace("Widget ", "Widget    "),
                    ),
                ):
                    result = extract_data("supplier.pdf", templates=[template])
                self.assertEqual(
                    result.get("lines"), [{"name": "Widget", "price_subtotal": 45.0}]
                )
                self.assertEqual(result["tax_lines"], [{"amount": 9.0}])
                self.assertEqual(result["amount"], 54.0)

    @needs_pdftotext
    def test_explicit_backend_bypasses_template_pin(self) -> None:
        from invoice2data.__main__ import extract_data
        from invoice2data.extract.loader import read_templates
        from invoice2data.input import pdfium

        if not pdfium.is_available():
            self.skipTest("pypdfium2 not installed")
        templates = read_templates()
        aws = "tests/compare/AmazonWebServices.pdf"
        # The AWS template is pinned to pdftotext (its line-item table needs
        # -layout). Auto mode honours the pin (full lines); forcing pdfium must
        # bypass it (pypdfium2 yields no line items here).
        auto = extract_data(aws, templates, None)
        forced = extract_data(aws, templates, "pdfium")
        self.assertTrue(auto.get("lines"), "auto/pin should yield line items")
        self.assertFalse(forced.get("lines"), "explicit pdfium should bypass pin")

    def test_pdfium_to_text_normalised(self) -> None:
        from invoice2data.input import pdfium

        if not pdfium.is_available():
            self.skipTest("pypdfium2 not installed")
        text = pdfium.to_text("tests/compare/oyo.pdf")
        self.assertGreater(len(text.strip()), 0)
        # Carriage returns and zero-width markers are normalised away so the
        # line parser and templates (which work in terms of "\n") behave.
        self.assertNotIn("\r", text)
        self.assertNotIn("￾", text)
        self.assertNotIn("﻿", text)


class TestCamelotPlugin(unittest.TestCase):
    """Cover the optional camelot table-extraction plugin."""

    def test_rows_to_records_with_header(self) -> None:
        from invoice2data.extract.plugins.camelot import _rows_to_records

        rows = [["Item", "Qty"], ["Widget", "2"], ["Gadget", "1"]]
        self.assertEqual(
            _rows_to_records(rows, header=True),
            [{"Item": "Widget", "Qty": "2"}, {"Item": "Gadget", "Qty": "1"}],
        )

    def test_rows_to_records_without_header(self) -> None:
        from invoice2data.extract.plugins.camelot import _rows_to_records

        rows = [["Widget", "2"], ["Gadget", "1"]]
        recs = _rows_to_records(rows, header=False)
        self.assertEqual(recs[0], {"col_0": "Widget", "col_1": "2"})

    def test_camelot_extracts_lattice_table(self) -> None:
        from invoice2data.extract.plugins import camelot

        if not camelot.is_available():
            self.skipTest("camelot-py not installed")
        output: dict[str, Any] = {}
        template = {
            "template_name": "camelot-test",
            "camelot": {"flavor": "lattice", "pages": "1", "field": "lines"},
        }
        camelot.extract(template, "", output, "tests/files/camelot-example.pdf")
        self.assertIn("lines", output)
        self.assertGreater(len(output["lines"]), 0)
        self.assertIsInstance(output["lines"][0], dict)

    def test_camelot_no_invoice_file_is_safe(self) -> None:
        from invoice2data.extract.plugins import camelot

        output: dict[str, Any] = {}
        # Missing the file path must no-op, never raise.
        camelot.extract({"template_name": "t", "camelot": {}}, "", output, None)
        self.assertEqual(output, {})


class TestLineFieldNormalization(unittest.TestCase):
    """Cover schema.normalize_line_fields (canonical line/tax_line vocabulary)."""

    def test_line_aliases_normalized(self) -> None:
        from invoice2data.extract.schema import normalize_line_fields

        out: dict[str, Any] = {
            "lines": [{"description": "Widget", "unit_price": "1.00", "qty": 2}],
            "tax_lines": [{"vat_rate": "21"}],
        }
        normalize_line_fields(out)
        self.assertEqual(
            out["lines"][0], {"name": "Widget", "price_unit": "1.00", "qty": 2}
        )
        self.assertEqual(out["tax_lines"][0], {"line_tax_percent": "21"})

    def test_product_is_not_aliased(self) -> None:
        from invoice2data.extract.schema import normalize_line_fields

        out: dict[str, Any] = {"lines": [{"product": "ABC", "name": "Widget"}]}
        normalize_line_fields(out)
        # product is a distinct field (product matching), never folded into name.
        self.assertEqual(out["lines"][0], {"product": "ABC", "name": "Widget"})

    def test_existing_canonical_value_wins(self) -> None:
        from invoice2data.extract.schema import normalize_line_fields

        out: dict[str, Any] = {"lines": [{"name": "Real", "description": "Alias"}]}
        normalize_line_fields(out)
        self.assertEqual(out["lines"][0]["name"], "Real")


if __name__ == "__main__":
    unittest.main()
