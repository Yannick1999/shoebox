"""Deterministic, content-addressed identifier generation.

Same logical content -> same id, byte for byte, across runs.
Used so that re-processing the same shoebox produces an identical Report.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Final

# ASCII Unit Separator. Inserted between parts so that
# content_hash("ab", "c") != content_hash("a", "bc").
_SEP: Final[bytes] = b"\x1f"


def _serialize(part: object) -> bytes:
    if isinstance(part, bytes):
        return part
    if isinstance(part, Decimal):
        # Canonical: avoid scientific notation, fixed point.
        return format(part, "f").encode()
    if isinstance(part, datetime):
        return part.isoformat().encode()
    if isinstance(part, date):
        return part.isoformat().encode()
    if isinstance(part, Enum):
        return str(part.value).encode()
    return str(part).encode()


def content_hash(*parts: object, length: int = 16) -> str:
    """Return a stable hex digest derived from the given parts.

    Parts are serialized canonically and joined with a unit separator so that
    different concatenations produce different hashes.
    """
    h = hashlib.sha256()
    for p in parts:
        h.update(_serialize(p))
        h.update(_SEP)
    return h.hexdigest()[:length]


def transaction_id(
    date_: date,
    amount: Decimal,
    merchant: str,
    source: object,
    source_ref: str = "",
) -> str:
    """ID factory for transactions.

    `source_ref` (e.g. 'visa.pdf:p1:l7') is appended when supplied, so two
    physically distinct rows with otherwise identical content get distinct IDs.
    Without it (default), the id is purely a hash of logical content — used
    when callers want dedup-by-content semantics.
    """
    parts: list[object] = [date_, amount, merchant.lower().strip(), source]
    if source_ref:
        parts.append(source_ref)
    return f"txn_{content_hash(*parts)}"


def invoice_id(client: str, date_sent: date, amount: Decimal) -> str:
    """ID factory for invoices."""
    return f"inv_{content_hash(client.lower().strip(), date_sent, amount)}"


def anomaly_id(kind: object, *refs: object) -> str:
    """ID factory for anomalies. Same kind + same refs -> same id."""
    return f"ano_{content_hash(kind, *refs)}"
