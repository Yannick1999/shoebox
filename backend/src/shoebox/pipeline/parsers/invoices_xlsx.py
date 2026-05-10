"""Parser for the freelancer's outgoing invoices spreadsheet.

The sheet has 5 columns: Client | Description | Amount | Date Sent | Date Paid.

Pain points the parser handles:
- Dates are entered in 5 different free-form formats:
    "1/5/2025", "Jan 18, 25", "February 15, 2025",
    "Mar 28 - 2025", "3/18/25"
  We use dateutil with dayfirst=False (en-CA / US convention, confirmed by the
  fact that "1/5/2025" describes a January-milestone invoice sent on Jan 5, not
  May 1). fuzzy=True lets us swallow stray punctuation like " - ".
- Date Paid may be blank (the invoice is outstanding).
- The sheet has many trailing blank rows; we stop at the first row whose Client
  cell is empty.
- Amounts are floats from Excel (e.g. 3500.0) — parse_money normalizes.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from dateutil import parser as dateutil_parser
from openpyxl import load_workbook

from shoebox.domain.enums import InvoiceStatus
from shoebox.domain.ids import invoice_id
from shoebox.domain.models import Invoice
from shoebox.domain.money import parse_money


def parse_invoices_xlsx(path: str | Path) -> list[Invoice]:
    """Read the invoices spreadsheet and return one Invoice per non-blank row."""
    path = Path(path)
    wb = load_workbook(path, data_only=True, read_only=True)
    ws = wb.active

    invoices: list[Invoice] = []
    rows = ws.iter_rows(values_only=True)
    header = next(rows, None)
    if header is None:
        return invoices

    expected = {"client", "description", "amount", "date sent", "date paid"}
    norm_header = [str(h).strip().lower() if h else "" for h in header]
    if not expected.issubset(set(norm_header)):
        raise ValueError(
            f"invoices.xlsx is missing expected columns. Found: {norm_header}"
        )
    col = {name: norm_header.index(name) for name in expected}

    for row_num, row in enumerate(rows, start=2):
        client = _str_or_none(row[col["client"]])
        if not client:
            # Stop at first fully blank row — sheet has many trailing empties.
            break

        description = _str_or_none(row[col["description"]]) or ""
        amount = parse_money(row[col["amount"]])

        raw_sent = _str_or_none(row[col["date sent"]]) or ""
        raw_paid = _str_or_none(row[col["date paid"]])
        date_sent = _parse_date_or_raise(raw_sent, where=f"row {row_num}, Date Sent")
        date_paid = _parse_date_lenient(raw_paid)

        status = InvoiceStatus.PAID if date_paid else InvoiceStatus.OUTSTANDING

        invoices.append(
            Invoice(
                id=invoice_id(client, date_sent, amount),
                client=client,
                description=description,
                amount=amount,
                date_sent=date_sent,
                date_paid=date_paid,
                status=status,
                raw_date_sent=raw_sent,
                raw_date_paid=raw_paid,
            )
        )

    wb.close()
    return invoices


def _str_or_none(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        s = value.strip()
        return s or None
    # openpyxl returns datetime objects for date-typed cells; isoformat is safe.
    return str(value).strip() or None


def _parse_date_or_raise(raw: str, *, where: str) -> date:
    parsed = _parse_date_lenient(raw)
    if parsed is None:
        raise ValueError(f"could not parse date {raw!r} ({where})")
    return parsed


def _parse_date_lenient(raw: str | None) -> date | None:
    """Return a date or None. Tolerates the 5 formats observed in the wild."""
    if not raw:
        return None
    s = raw.strip()
    if not s:
        return None
    # Try strict-ish first (en-CA / US: month-first), then fuzzy.
    for kwargs in ({"dayfirst": False, "fuzzy": False}, {"dayfirst": False, "fuzzy": True}):
        try:
            return dateutil_parser.parse(s, **kwargs).date()
        except (ValueError, TypeError, OverflowError):
            continue
    return None
