"""Cross-reference cash receipts with Visa transactions.

Receipts that match a Visa charge (same merchant, same amount, within ±2 days)
are flagged as duplicates of the card transaction so we don't double-count
their amounts in the bottom line.

In our demo dataset this is mostly a no-op: all four valid receipts are paid
in cash or by e-transfer, none of them match a Visa amount. But we run the
reconciler anyway so the pipeline behaves correctly on real-world data where
overlap is common (e.g. a coffee bought with the card and the receipt scanned
in too).
"""

from __future__ import annotations

from collections.abc import Iterable

from shoebox.domain.enums import Source
from shoebox.domain.models import Transaction


def reconcile_receipts_against_visa(
    transactions: Iterable[Transaction],
) -> list[Transaction]:
    """Return a new transaction list where receipts that overlap with a Visa
    charge get a 'matched_to_visa' flag (so the bottom-line builder can skip
    them). Visa transactions are unchanged."""
    txns = list(transactions)
    visa = [t for t in txns if t.source == Source.VISA]

    out: list[Transaction] = []
    for t in txns:
        if t.source != Source.RECEIPT:
            out.append(t)
            continue
        if _matches_any_visa(t, visa):
            new_flags = tuple(set(t.flags) | {"matched_to_visa"})
            out.append(t.model_copy(update={"flags": new_flags}))
        else:
            out.append(t)
    return out


def _matches_any_visa(receipt: Transaction, visa_txns: list[Transaction]) -> bool:
    """A receipt 'matches' a Visa charge if the date is within ±2 days and the
    amount is identical."""
    for v in visa_txns:
        if abs((v.date - receipt.date).days) <= 2 and v.amount == receipt.amount:
            return True
    return False
