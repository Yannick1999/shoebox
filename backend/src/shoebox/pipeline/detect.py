"""Detectors — pure functions over already-classified transactions and invoices.

Each function returns a list of Anomaly objects. They are independent of each
other; the pipeline calls them all and concatenates their outputs.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from shoebox.domain.enums import (
    AnomalyKind,
    Category,
    InvoiceStatus,
    Severity,
)
from shoebox.domain.ids import anomaly_id
from shoebox.domain.models import Anomaly, Invoice, Transaction

# ───────────────────────── duplicates ─────────────────────────


def detect_duplicates(transactions: Iterable[Transaction]) -> list[Anomaly]:
    """Find groups of charges with identical date+amount+normalized merchant.

    The Visa statement contains 3 such groups (real bank double-billing):
      - ADOBE *CREATIVE CL  $74.99  Jan 6
      - SHOPIFY* 1234567    $39.00  Feb 15
      - VRBO COWORKING MTL  $35.00  Mar 10
    """
    groups: dict[tuple[date, Decimal, str], list[Transaction]] = defaultdict(list)
    for t in transactions:
        key = (t.date, t.amount, _normalize_merchant(t.merchant))
        groups[key].append(t)

    out: list[Anomaly] = []
    for (txn_date, amount, _merchant), members in groups.items():
        if len(members) < 2:
            continue
        ids = sorted(m.id for m in members)
        merchant = members[0].merchant
        out.append(
            Anomaly(
                id=anomaly_id(AnomalyKind.DUPLICATE_CHARGE, *ids),
                kind=AnomalyKind.DUPLICATE_CHARGE,
                severity=Severity.WARNING,
                title=f"Duplicate charge: {merchant} ${amount} ({len(members)}×)",
                message=(
                    f"{len(members)} identical charges from {merchant} on "
                    f"{txn_date.isoformat()} for ${amount}. Likely a real "
                    "double-billing — contact the bank to dispute."
                ),
                references=tuple(ids),
                suggested_action="Open a dispute with the bank for the duplicate.",
            )
        )
    return out


# ───────────────────────── refunds ─────────────────────────


def detect_refunds(transactions: Iterable[Transaction]) -> list[Anomaly]:
    """For every negative-amount transaction, surface it as a refund anomaly.

    When possible, link the refund to the original positive charge from the
    same merchant within the prior 60 days. The Staples toner return matches
    cleanly; the Adobe downgrade refund has no exact-amount original (the
    monthly subscription was $74.99, the refund is -$40.00) so we surface it
    as an unmatched refund.
    """
    txns = list(transactions)
    positives = [t for t in txns if t.amount > 0]
    refunds = [t for t in txns if t.amount < 0]

    out: list[Anomaly] = []
    for r in refunds:
        match = _find_original_charge(r, positives)
        refs = [r.id] + ([match.id] if match else [])
        if match:
            title = f"Refund matched: {r.merchant} ${r.amount}"
            message = (
                f"Refund of ${r.amount} from {r.merchant} on {r.date} "
                f"matches an original charge of ${match.amount} on {match.date}."
            )
            severity = Severity.INFO
            action = "Make sure your accounting reflects this refund."
        else:
            title = f"Unmatched refund: {r.merchant} ${r.amount}"
            message = (
                f"Refund of ${r.amount} from {r.merchant} on {r.date}. "
                "No exact-amount original charge found — likely a partial refund "
                "or a plan-change credit (e.g. subscription downgrade)."
            )
            severity = Severity.INFO
            action = "Verify with the merchant if needed; record the credit."

        out.append(
            Anomaly(
                id=anomaly_id(AnomalyKind.REFUND_DETECTED, *refs),
                kind=AnomalyKind.REFUND_DETECTED,
                severity=severity,
                title=title,
                message=message,
                references=tuple(refs),
                suggested_action=action,
            )
        )
    return out


def _find_original_charge(
    refund: Transaction, positives: list[Transaction]
) -> Transaction | None:
    """Match a refund to the most likely original charge."""
    target_amount = -refund.amount
    target_merchant = _normalize_merchant(refund.merchant)
    window_start = refund.date - timedelta(days=60)
    candidates = [
        p
        for p in positives
        if _normalize_merchant(p.merchant) == target_merchant
        and p.amount == target_amount
        and window_start <= p.date <= refund.date
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.date)


# ───────────────────────── personal-on-business-card ─────────────────────────


def detect_personal_charges(transactions: Iterable[Transaction]) -> list[Anomaly]:
    """One anomaly per personal-classified transaction (so each can be overridden)."""
    out: list[Anomaly] = []
    for t in transactions:
        if t.category != Category.PERSONAL:
            continue
        out.append(
            Anomaly(
                id=anomaly_id(AnomalyKind.PERSONAL_ON_BUSINESS_CARD, t.id),
                kind=AnomalyKind.PERSONAL_ON_BUSINESS_CARD,
                severity=Severity.WARNING,
                title=f"Personal charge on business card: {t.merchant} ${t.amount}",
                message=(
                    f"This {t.date.isoformat()} charge for ${t.amount} at {t.merchant} "
                    "looks personal. Reimburse the business account or override the "
                    "classification if it was actually a business expense."
                ),
                references=(t.id,),
                suggested_action="Transfer the amount from your personal account back to the business account.",
            )
        )
    return out


# ───────────────────────── outstanding invoices ─────────────────────────


def detect_outstanding_invoices(
    invoices: Iterable[Invoice], *, today: date
) -> list[Anomaly]:
    """For each unpaid invoice, compute days outstanding and emit an anomaly.

    `today` is injected so the pipeline stays deterministic in tests.
    """
    out: list[Anomaly] = []
    for inv in invoices:
        if inv.status != InvoiceStatus.OUTSTANDING:
            continue
        days = (today - inv.date_sent).days
        severity = (
            Severity.ERROR if days > 30
            else Severity.WARNING if days > 14
            else Severity.INFO
        )
        out.append(
            Anomaly(
                id=anomaly_id(AnomalyKind.OUTSTANDING_INVOICE, inv.id),
                kind=AnomalyKind.OUTSTANDING_INVOICE,
                severity=severity,
                title=f"{inv.client}: ${inv.amount} unpaid ({days} days)",
                message=(
                    f"Invoice for '{inv.description}' was sent on "
                    f"{inv.date_sent.isoformat()} and remains unpaid after "
                    f"{days} days."
                ),
                references=(inv.id,),
                suggested_action=f"Send a payment reminder to {inv.client}.",
            )
        )
    return out


# ───────────────────────── helpers ─────────────────────────


def _normalize_merchant(name: str) -> str:
    """Lowercase + strip card-network noise so 'SHOPIFY* 1234567' == 'SHOPIFY 9999'."""
    s = name.upper().strip()
    # Strip trailing card-routing suffixes: ' *DIGITS', ' #DIGITS'
    s = re.sub(r"\s*[*#]\s*\d+\s*$", "", s)
    s = re.sub(r"\s+", " ", s)
    return s
