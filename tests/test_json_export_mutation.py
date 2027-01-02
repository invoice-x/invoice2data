"""JSON export should leave invoice data available for reuse."""

import datetime
import json
from pathlib import Path

from invoice2data.output import to_json


def test_json_export_preserves_dates(tmp_path: Path) -> None:
    """Format both invoice and line dates without changing the input."""
    issued = datetime.datetime(2024, 5, 2, 12, 0)
    service = datetime.date(2024, 4, 30)
    invoice = {"date": issued, "lines": [{"service_date": service}]}
    target = tmp_path / "invoice.json"

    to_json.write_to_file([invoice], str(target), date_format="%d/%m/%Y")

    assert json.loads(target.read_text(encoding="utf-8")) == [
        {"date": "02/05/2024", "lines": [{"service_date": "30/04/2024"}]}
    ]
    assert invoice == {"date": issued, "lines": [{"service_date": service}]}
