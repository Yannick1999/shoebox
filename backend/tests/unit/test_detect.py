"""Unit tests for the detectors.

Each detector is exercised in isolation with synthetic Transactions / Invoices.
"""

from datetime import date
from decimal import Decimal

from shoebox.domain.enums import (
    AnomalyKind,
    Category,
    InvoiceStatus,
    PaymentMethod,
    Severity,
    Source,
)
from shoebox.domain.ids import invoice_id, transaction_id
from shoebox.domain.models import Invoice, Transaction
from shoebox.pipeline.detect import (
    detect_duplicates,
    detect_outstanding_invoices,
    detect_personal_charges,
    detect_refunds,
)


def _t(merchant: str, amount: str, day: int, *, category: Category = Category.UNCLASSIFIED, ref: str = "v") -> Transaction:
    d = date(2025, 2, day)
    a = Decimal(amount)
    return Transaction(
        id=transaction_id(d, a, merchant, Source.VISA, source_ref=f"{ref}:{day}"),
        date=d,
        amount=a,
        merchant=merchant,
        source=Source.VISA,
        source_ref=f"{ref}:{day}",
        payment_method=PaymentMethod.CARD,
        category=category,
    )


# ───────────────────────── duplicates ─────────────────────────


def test_detect_duplicates_finds_exact_match() -> None:
    txns = [
        _t("ADOBE *CREATIVE CL", "74.99", 6, ref="a"),
        _t("ADOBE *CREATIVE CL", "74.99", 6, ref="b"),
        _t("CANVA.COM", "16.99", 6),
    ]
    anomalies = detect_duplicates(txns)
    assert len(anomalies) == 1
    a = anomalies[0]
    assert a.kind == AnomalyKind.DUPLICATE_CHARGE
    assert a.severity == Severity.WARNING
    assert "ADOBE" in a.title
    assert len(a.references) == 2


def test_detect_duplicates_normalizes_card_network_noise() -> None:
    """SHOPIFY* 1234567 and SHOPIFY* 9999999 should be treated as the same merchant."""
    txns = [
        _t("SHOPIFY* 1234567", "39.00", 15, ref="a"),
        _t("SHOPIFY* 9999999", "39.00", 15, ref="b"),
    ]
    anomalies = detect_duplicates(txns)
    assert len(anomalies) == 1


def test_detect_duplicates_distinct_dates_dont_collide() -> None:
    txns = [
        _t("ADOBE", "74.99", 6, ref="a"),
        _t("ADOBE", "74.99", 7, ref="b"),
    ]
    assert detect_duplicates(txns) == []


def test_detect_duplicates_distinct_amounts_dont_collide() -> None:
    txns = [
        _t("ADOBE", "74.99", 6, ref="a"),
        _t("ADOBE", "54.99", 6, ref="b"),
    ]
    assert detect_duplicates(txns) == []


# ───────────────────────── refunds ─────────────────────────


def test_detect_refund_matches_original_when_amount_aligns() -> None:
    """Staples paid $32.49 then refunded -$32.49 — these should match."""
    txns = [
        _t("STAPLES #0312", "32.49", 12),
        _t("STAPLES #0312", "-32.49", 14),
    ]
    anomalies = detect_refunds(txns)
    assert len(anomalies) == 1
    a = anomalies[0]
    assert a.kind == AnomalyKind.REFUND_DETECTED
    assert a.severity == Severity.INFO
    assert "matched" in a.title.lower()
    assert len(a.references) == 2


def test_detect_refund_unmatched_when_amount_doesnt_align() -> None:
    """Adobe $74.99 charge then -$40.00 refund (a downgrade credit) — no exact match."""
    txns = [
        _t("ADOBE *CREATIVE CL", "74.99", 6),
        _t("ADOBE *CREATIVE CL", "-40.00", 14),
    ]
    anomalies = detect_refunds(txns)
    assert len(anomalies) == 1
    a = anomalies[0]
    assert a.kind == AnomalyKind.REFUND_DETECTED
    assert "unmatched" in a.title.lower()
    assert len(a.references) == 1  # only the refund itself


def test_detect_refund_no_refunds_means_no_anomalies() -> None:
    txns = [_t("GOOGLE", "8.28", 3)]
    assert detect_refunds(txns) == []


# ───────────────────────── personal charges ─────────────────────────


def test_detect_personal_charges_one_anomaly_per_charge() -> None:
    """Each personal-classified transaction produces its own anomaly so the
    user can override each one individually."""
    txns = [
        _t("PETCO #4521", "47.83", 23, category=Category.PERSONAL),
        _t("NETFLIX.COM", "16.99", 10, category=Category.PERSONAL),
        _t("ADOBE", "74.99", 6, category=Category.BUSINESS_EXPENSE),
    ]
    anomalies = detect_personal_charges(txns)
    assert len(anomalies) == 2
    assert all(a.kind == AnomalyKind.PERSONAL_ON_BUSINESS_CARD for a in anomalies)
    titles = " ".join(a.title for a in anomalies)
    assert "PETCO" in titles
    assert "NETFLIX" in titles


def test_detect_personal_ignores_non_personal_categories() -> None:
    txns = [
        _t("ADOBE", "74.99", 6, category=Category.BUSINESS_EXPENSE),
        _t("STAPLES", "-32.49", 14, category=Category.REFUND),
    ]
    assert detect_personal_charges(txns) == []


# ───────────────────────── outstanding invoices ─────────────────────────


def _inv(client: str, amount: str, sent_day: int, paid: bool = False) -> Invoice:
    sent = date(2025, 3, sent_day)
    paid_date = date(2025, 4, 15) if paid else None
    a = Decimal(amount)
    return Invoice(
        id=invoice_id(client, sent, a),
        client=client,
        description=f"work for {client}",
        amount=a,
        date_sent=sent,
        date_paid=paid_date,
        status=InvoiceStatus.PAID if paid else InvoiceStatus.OUTSTANDING,
        raw_date_sent=sent.isoformat(),
        raw_date_paid=paid_date.isoformat() if paid_date else None,
    )


def test_detect_outstanding_invoices_basic() -> None:
    today = date(2025, 5, 10)
    invoices = [
        _inv("GreenLoop Technologies", "1750.00", sent_day=15),
        _inv("Atelier Nomade", "1500.00", sent_day=22),
        _inv("BrightPath Marketing", "3500.00", sent_day=4, paid=True),
    ]
    anomalies = detect_outstanding_invoices(invoices, today=today)
    assert len(anomalies) == 2
    # Both are >30 days old by 2025-05-10 -> ERROR severity
    assert all(a.severity == Severity.ERROR for a in anomalies)


def test_detect_outstanding_invoices_severity_scales_with_age() -> None:
    """severity: <=14d -> INFO, 15-30d -> WARNING, >30d -> ERROR."""
    today = date(2025, 4, 10)
    invoices = [
        _inv("Old", "100.00", sent_day=4),       # 2025-03-04 -> 37 days -> ERROR
        _inv("Medium", "100.00", sent_day=22),   # 2025-03-22 -> 19 days -> WARNING
    ]
    anomalies = detect_outstanding_invoices(invoices, today=today)
    by_client = {a.title.split(":")[0]: a for a in anomalies}
    assert by_client["Old"].severity == Severity.ERROR
    assert by_client["Medium"].severity == Severity.WARNING


def test_detect_outstanding_invoices_pure_with_today() -> None:
    """The detector is deterministic given the same `today`."""
    today = date(2025, 5, 10)
    invoices = [_inv("X", "100.00", sent_day=15)]
    a = detect_outstanding_invoices(invoices, today=today)
    b = detect_outstanding_invoices(invoices, today=today)
    assert [x.model_dump() for x in a] == [x.model_dump() for x in b]
