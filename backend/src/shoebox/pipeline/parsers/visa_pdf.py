"""Parser for the National Credit Union Visa Infinite Business statement.

The PDF is positioned text (not a true table), so we extract raw text per page
and use line-level regex. The format is stable:

    January 2025
    TRANS ID      DATE     DESCRIPTION              AMOUNT
    TXN-0103-001  Jan 03   GOOGLE *WORKSPACE        $8.28
    TXN-0214-001  Feb 14   ADOBE *CREATIVE CL       –$40.00   ← refund (en-dash)

Notes:
- TXN IDs are NOT unique. The Adobe Jan-6 charge appears twice with the same
  TXN ID (a real bank double-billing, not a parsing artifact). We preserve
  both occurrences as distinct Transactions; the duplicate detector flags them.
- Amounts use U+2013 EN DASH for negatives (refunds). parse_money handles it.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pdfplumber

from shoebox.domain.enums import PaymentMethod, Source
from shoebox.domain.ids import transaction_id
from shoebox.domain.models import Transaction
from shoebox.domain.money import parse_money

# Month section header, e.g. "January 2025".
_MONTH_HEADER_RE = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\s*$")

# Single transaction line.
# Example matched:  "TXN-0214-001 Feb 14 ADOBE *CREATIVE CL –$40.00"
_TXN_LINE_RE = re.compile(
    r"^(?P<txnid>TXN-\d{4}-\d{3})\s+"
    r"(?P<mon>[A-Za-z]{3})\s+(?P<day>\d{1,2})\s+"
    r"(?P<desc>.+?)\s+"
    r"(?P<amount>[–\-−]?\$?[\d,.]+)\s*$"
)

_MONTH_ABBR = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def parse_visa_pdf(path: str | Path) -> list[Transaction]:
    """Read the Visa PDF and return Transactions, in document order."""
    path = Path(path)
    transactions: list[Transaction] = []
    current_year: int | None = None

    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            for line_num, raw_line in enumerate(text.splitlines(), start=1):
                line = raw_line.strip()
                if not line:
                    continue

                month_match = _MONTH_HEADER_RE.match(line)
                if month_match:
                    current_year = int(month_match.group(2))
                    continue

                txn_match = _TXN_LINE_RE.match(line)
                if not txn_match:
                    continue

                if current_year is None:
                    # Defensive: a transaction line before any month header.
                    # We skip rather than assume a year.
                    continue

                txn = _build_transaction(
                    txnid=txn_match["txnid"],
                    month=txn_match["mon"],
                    day=int(txn_match["day"]),
                    description=txn_match["desc"].strip(),
                    amount_str=txn_match["amount"],
                    year=current_year,
                    source_ref=f"{path.name}:p{page_num}:l{line_num}",
                )
                transactions.append(txn)

    return transactions


def _build_transaction(
    *,
    txnid: str,
    month: str,
    day: int,
    description: str,
    amount_str: str,
    year: int,
    source_ref: str,
) -> Transaction:
    month_num = _MONTH_ABBR[month[:3].title()]
    txn_date = date(year, month_num, day)
    amount = parse_money(amount_str)

    return Transaction(
        id=transaction_id(
            txn_date, amount, description, Source.VISA, source_ref=source_ref
        ),
        date=txn_date,
        amount=amount,
        currency="CAD",
        merchant=description,
        description=f"Visa TXN {txnid}",
        source=Source.VISA,
        source_ref=source_ref,
        payment_method=PaymentMethod.CARD,
    )
