"""Integration tests for the Visa PDF parser against the bundled demo data.

These tests assert the exact shape of what parse_visa_pdf() returns on the
Q1 2025 statement that ships with the challenge.
"""

from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from shoebox.domain.enums import PaymentMethod, Source
from shoebox.pipeline.parsers.visa_pdf import parse_visa_pdf


def test_extracts_all_36_transactions(visa_pdf: Path) -> None:
    """36 = 12 per month × 3. Three of those are real bank duplicates that we
    intentionally preserve (Adobe Jan 6, Shopify Feb 15, VRBO Mar 10) so the
    duplicate detector can flag them later. Two more are refunds."""
    txns = parse_visa_pdf(visa_pdf)
    assert len(txns) == 36


def test_preserves_duplicate_adobe_charge(visa_pdf: Path) -> None:
    """The Visa PDF lists ADOBE *CREATIVE CL twice on Jan 6 (real double-billing).

    Our parser must keep both as distinct Transactions; the duplicate detector
    flags them later as an anomaly.
    """
    txns = parse_visa_pdf(visa_pdf)
    adobe_jan_6 = [
        t for t in txns
        if t.date == date(2025, 1, 6)
        and "ADOBE" in t.merchant
        and t.amount == Decimal("74.99")
    ]
    assert len(adobe_jan_6) == 2
    # Both have unique IDs (provenance differs by line position).
    assert adobe_jan_6[0].id != adobe_jan_6[1].id


def test_handles_endash_refund_for_adobe(visa_pdf: Path) -> None:
    """The Adobe downgrade refund on Feb 14 uses U+2013 EN DASH for the negative."""
    txns = parse_visa_pdf(visa_pdf)
    refunds = [t for t in txns if t.amount < 0]
    adobe_refund = next(t for t in refunds if "ADOBE" in t.merchant and t.date == date(2025, 2, 14))
    assert adobe_refund.amount == Decimal("-40.00")


def test_handles_endash_refund_for_staples(visa_pdf: Path) -> None:
    """The Staples toner return on Mar 14 — confirmed in notes.txt."""
    txns = parse_visa_pdf(visa_pdf)
    staples_refund = next(
        t for t in txns
        if "STAPLES" in t.merchant
        and t.date == date(2025, 3, 14)
    )
    assert staples_refund.amount == Decimal("-32.49")


def test_petco_charge_preserved_with_full_merchant(visa_pdf: Path) -> None:
    """notes.txt tells us this was personal (Baxter the dog)."""
    txns = parse_visa_pdf(visa_pdf)
    petco = next(t for t in txns if "PETCO" in t.merchant)
    assert petco.date == date(2025, 1, 23)
    assert petco.amount == Decimal("47.83")
    assert petco.merchant == "PETCO #4521"


def test_all_transactions_have_card_payment_method(visa_pdf: Path) -> None:
    txns = parse_visa_pdf(visa_pdf)
    assert all(t.payment_method == PaymentMethod.CARD for t in txns)


def test_all_transactions_have_visa_source(visa_pdf: Path) -> None:
    txns = parse_visa_pdf(visa_pdf)
    assert all(t.source == Source.VISA for t in txns)


def test_source_ref_includes_page_and_line(visa_pdf: Path) -> None:
    txns = parse_visa_pdf(visa_pdf)
    # All refs should look like 'Visa_Statement_Q12025.pdf:pN:lN'.
    assert all(":p" in t.source_ref and ":l" in t.source_ref for t in txns)


def test_parser_is_deterministic(visa_pdf: Path) -> None:
    """Same PDF in -> same Transaction list out, byte-for-byte."""
    a = parse_visa_pdf(visa_pdf)
    b = parse_visa_pdf(visa_pdf)
    assert [t.model_dump() for t in a] == [t.model_dump() for t in b]


def test_distribution_across_months(visa_pdf: Path) -> None:
    """Sanity check the volume per month."""
    txns = parse_visa_pdf(visa_pdf)
    by_month = Counter(t.date.month for t in txns)
    assert by_month[1] == 12
    assert by_month[2] == 12
    assert by_month[3] == 12
