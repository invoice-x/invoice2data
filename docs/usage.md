# Usage

Basic usage — process PDF files and write the result to CSV:

```bash
invoice2data invoice.pdf
invoice2data invoice.txt
invoice2data *.pdf
```

The full list of options is in the command-line reference at the bottom of this
page (or run `invoice2data --help`).

## Input readers

invoice2data picks a backend automatically (a cascade — see {doc}`how-it-works`),
or you can force one with `--input-reader`:

```bash
invoice2data --input-reader pdfium invoice.pdf       # default, no system deps
invoice2data --input-reader pdftotext invoice.pdf    # layout-preserving (poppler)
invoice2data --input-reader text invoice.txt
invoice2data --input-reader pdfminer invoice.pdf
invoice2data --input-reader pdfplumber invoice.pdf
invoice2data --input-reader tesseract invoice.pdf    # OCR
invoice2data --input-reader ocrmypdf invoice.pdf     # OCR
invoice2data --input-reader doctr invoice.pdf        # local deep-learning OCR
invoice2data --input-reader paddleocr invoice.pdf    # local deep-learning OCR
invoice2data --input-reader gvision invoice.pdf      # Google Cloud Vision
```

See {doc}`installation` for the extras each backend needs.

- **gvision** needs the `GOOGLE_APPLICATION_CREDENTIALS` env var and a Google Cloud
  bucket name (the `GOOGLE_CLOUD_BUCKET_NAME` env var, or the `to_text` argument).
- **ocrmypdf** can clean noisy scans: any
  [OCRmyPDF option](https://ocrmypdf.readthedocs.io/) (`deskew`, `clean`,
  `rotate_pages`, `optimize`, ...) is forwarded to `ocrmypdf.ocr`. As a library,
  `invoice2data.input.ocrmypdf.pre_process_pdf(path, pre_conf=...)` returns the
  path to the cleaned, OCR-layered (usually smaller) PDF.

## Output

```bash
invoice2data --output-format csv invoice.pdf
invoice2data --output-format json invoice.pdf
invoice2data --output-format xml invoice.pdf
```

Write to a custom name or folder (you must set `--output-format` to create an
`--output-name`):

```bash
invoice2data --output-format csv --output-name myinvoices/invoices.csv invoice.pdf
```

Stream to a standard stream instead of a file with `--output-name -` (or
`/dev/stdout`, `/dev/stderr`) — logs go to stderr, so stdout stays clean for
piping:

```bash
invoice2data --output-format json --output-name - invoice.pdf | jq .
```

## Templates

```bash
invoice2data --template-folder ACME-templates invoice.pdf                          # add your own
invoice2data --exclude-built-in-templates --template-folder ACME-templates *.pdf   # only yours
```

See {doc}`tutorial` for writing templates.

## Renaming / sorting files

Process a folder of invoices and copy renamed invoices to a new folder:

```bash
invoice2data --copy new_folder folder_with_invoices/*.pdf
```

If the generated archive name already exists, `--copy` and `--move` skip
that transfer and warn with both paths. The archived and incoming invoices
stay in place. The extraction stays in the output and the batch continues.
Two processes writing to the same archive can still overwrite each other's
files if both check the same name before either writes it.

## Debugging templates

```bash
invoice2data --debug my_invoice.pdf                 # dump the full debug output
invoice2data --debug-optimized-str my_invoice.pdf   # just the matched text
invoice2data --no-color my_invoice.pdf              # disable colored logs (or NO_COLOR=1)
```

For automation pipelines, emit machine-readable JSON logs (one object per line,
on stderr) and combine with `--output-name -`:

```bash
invoice2data --in-automation --output-format json --output-name - my_invoice.pdf
```

## Generating templates & AI

Draft a new template from a sample document. The builder suggests fields/regexes
from detected dates, amounts and IBAN/VAT/BIC, **and from common labels** — it
recognises `label: value` pairs with multilingual synonyms (e.g. `BTW`/`VAT`,
`KvK`/`CoC`/`Chamber of Commerce`, `Invoice No`/`Factuurnummer`), which lets it
identify label-only fields like the Chamber-of-Commerce number (just digits) and
anchor each regex on its label. If the total is printed with a decimal comma
(`1.234,56`), the draft also sets `decimal_separator: ','`. Totals grouped by
apostrophes (`1'234.56`) or spaces (`1 234.56`) are read as one number. It previews
what each field captures, then writes a `.yml` after you confirm:

```bash
invoice2data --new-template sample.pdf
invoice2data --new-template sample.pdf --ai            # draft with a configured LLM instead
invoice2data --new-template sample.pdf --interactive   # review/edit each field via prompts
```

When the sample uses a month name, the draft keeps the date order. For example,
a template drafted from `6 September 2026` also matches `11 October 2026`.
English month names work with the default installation. For French month names
such as `12 février 2026`, install `invoice2data[dateparser]`.

With `--interactive`, the builder walks you through each drafted field — showing
what it captures (after cleanup) and letting you keep, edit the regex, or skip it
— then offers to add fields it didn't detect. Captured values are cleaned up
automatically where useful: a VAT id keeps its dots in the capture but strips them
on output (`NL12.34.56.789.B01` → `NL123456789B01`), and a Chamber-of-Commerce
number drops an appended place name (`12345678 Amsterdam` → `12345678`).

As a last resort, let an LLM extract fields when **no template matches**:

```bash
invoice2data --ai-fallback invoice.pdf
```

Both AI paths are opt-in and configured via `INVOICE2DATA_AI_*` — see {doc}`ai`.

## Use as a Python library

```python
from invoice2data import extract_data

result = extract_data("path/to/my/file.pdf")
```

With your own templates:

```python
from invoice2data import extract_data
from invoice2data.extract.loader import read_templates

templates = read_templates("/path/to/your/templates/")
result = extract_data(filename, templates=templates)
```

Loading templates from a string (e.g. a database column or an API response)
instead of from disk, with `ordered_load`:

```python
import yaml
from invoice2data import extract_data
from invoice2data.extract.loader import ordered_load

templates = ordered_load(db_json_string)                          # JSON (default)
templates = ordered_load(db_yaml_string, loader=yaml.safe_load)   # or YAML
result = extract_data(filename, templates=templates)
```

By default `extract_data` returns `{}` when nothing matches. Pass
`raise_on_error=True` to get a typed `InvoiceProcessingError`
(`RequiredFieldsMissingError` / `NoTemplateFoundError`) instead — see the
{doc}`reference` for the full library API.

### Authoring camelot templates with Excalibur (or a notebook)

[Excalibur](https://github.com/camelot-dev/excalibur) is Camelot's visual web
UI for picking table regions on a PDF. Once you have saved a rule there, export
its `rule_options` JSON and turn it into a ready-to-paste template stanza:

```python
from invoice2data.extract.excalibur import excalibur_to_camelot_yaml

with open("excalibur_rule.json") as fh:
    rule_options = fh.read()

print(excalibur_to_camelot_yaml(rule_options, field="lines"))
```

The output is a `camelot:` block (one entry per page) that drops straight into
your template — pairs with the `invoice2data[camelot]` plugin.

Rules that target the same field contribute rows in rule order. If page 1
contains two bolts and page 2 contains five seals, the generated rules put
both rows in `lines`, with the bolts first. Use a different `field` for a
table you want to keep separate.

```{note}
Excalibur is slow-cadence (v1.0.1 in January 2025, nothing since). A Jupyter
notebook is a faster-iterating alternative for picking `table_areas` /
`columns`: load the PDF with `camelot.read_pdf(...)`, plot detected tables
with `camelot.plot(table, kind='contour')` until the regions look right, then
hand-build the rule and convert it the same way:

​    rule = {"flavor": "stream",
            "pages": {"1": {"table_areas": [...], "columns": [...]}}}
​    print(excalibur_to_camelot_yaml(rule))

`excalibur_to_camelot_yaml` accepts any dict in the same shape, so you do not
need Excalibur installed to use it.
```

## Command-line reference

```{eval-rst}
.. click:: invoice2data.__main__:main
    :prog: invoice2data
    :nested: full
```
