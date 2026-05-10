"""Integration tests for the receipts image parser against the bundled demo data.

The 5 demo receipts cover the full spectrum:
- beg.png         clean printed receipt
- pharmacy.png    clean printed receipt with sub-total/comptant traps
- parking.jpeg    photo of a crumpled receipt with PSM-6 fooling background noise
- artsupplies.jpeg  handwritten — Tesseract cannot read it
- chat_gpt.jpg    not a receipt at all (photo of a dachshund)
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

from shoebox.domain.enums import (
    AnomalyKind,
    PaymentMethod,
    Severity,
    Source,
)
from shoebox.pipeline.parsers.receipts_image import parse_receipts_dir


def test_three_receipts_parse_cleanly(receipts_dir: Path) -> None:
    """beg, pharmacy and parking all yield a Transaction."""
    result = parse_receipts_dir(receipts_dir)
    assert len(result.transactions) == 3
    merchants = {t.merchant.upper() for t in result.transactions}
    assert any("BUREAU" in m for m in merchants)
    assert any("JEAN COUTU" in m for m in merchants)
    assert any("STATIONNEMENT" in m for m in merchants)


def test_two_files_become_anomalies(receipts_dir: Path) -> None:
    """artsupplies (handwritten, unreadable) and chat_gpt (not a receipt at all)."""
    result = parse_receipts_dir(receipts_dir)
    assert len(result.anomalies) == 2
    refs = {ref for a in result.anomalies for ref in a.references}
    assert any("artsupplies" in r for r in refs)
    assert any("chat_gpt" in r for r in refs)


def test_chat_gpt_image_flagged_as_non_receipt(receipts_dir: Path) -> None:
    """The dachshund photo must surface as NON_RECEIPT_FILE so the user knows."""
    result = parse_receipts_dir(receipts_dir)
    chat_anomaly = next(
        a for a in result.anomalies if any("chat_gpt" in r for r in a.references)
    )
    # OCR returned high-confidence garbage ('PHARAOH HOUND'), so we mark it as
    # NON_RECEIPT_FILE rather than LOW_OCR_CONFIDENCE.
    assert chat_anomaly.kind == AnomalyKind.NON_RECEIPT_FILE
    assert chat_anomaly.severity == Severity.WARNING


def test_handwritten_receipt_flagged_with_appropriate_severity(receipts_dir: Path) -> None:
    """artsupplies.jpeg is a real receipt but Tesseract can't read it.

    It should be flagged so the user can review it manually, not silently dropped.
    """
    result = parse_receipts_dir(receipts_dir)
    art_anomaly = next(
        a for a in result.anomalies if any("artsupplies" in r for r in a.references)
    )
    assert art_anomaly.kind in {
        AnomalyKind.NON_RECEIPT_FILE,
        AnomalyKind.LOW_OCR_CONFIDENCE,
    }


def test_bureau_en_gros_receipt_amount(receipts_dir: Path) -> None:
    """The Bureau en Gros TOTAL is $40.80 — not the $35.49 sub-total or $50.00 comptant."""
    result = parse_receipts_dir(receipts_dir)
    beg = next(t for t in result.transactions if "BUREAU" in t.merchant.upper())
    assert beg.amount == Decimal("40.80")
    assert beg.date == date(2025, 1, 22)
    assert beg.payment_method == PaymentMethod.CASH


def test_pharmacy_receipt_picks_total_not_subtotal(receipts_dir: Path) -> None:
    """Jean Coutu has $12.99 sub-total, $14.94 total, $15.00 comptant.

    The scoring must pick $14.94.
    """
    result = parse_receipts_dir(receipts_dir)
    pharma = next(t for t in result.transactions if "JEAN COUTU" in t.merchant.upper())
    assert pharma.amount == Decimal("14.94")
    assert pharma.date == date(2025, 3, 20)


def test_parking_receipt_extracted_despite_noise(receipts_dir: Path) -> None:
    """Photo of a receipt on a wood table — PSM-6 fails, the cascade rescues it."""
    result = parse_receipts_dir(receipts_dir)
    parking = next(t for t in result.transactions if "STATIONNEMENT" in t.merchant.upper())
    assert parking.amount == Decimal("12.00")
    assert parking.date == date(2025, 2, 5)


def test_all_receipt_transactions_have_correct_source(receipts_dir: Path) -> None:
    result = parse_receipts_dir(receipts_dir)
    assert all(t.source == Source.RECEIPT for t in result.transactions)
    assert all(t.payment_method == PaymentMethod.CASH for t in result.transactions)


def test_source_ref_points_to_image_file(receipts_dir: Path) -> None:
    result = parse_receipts_dir(receipts_dir)
    for t in result.transactions:
        assert t.source_ref.startswith("receipts/")
        assert t.source_ref.endswith((".png", ".jpeg", ".jpg"))


def test_total_cash_spent_matches_expectation(receipts_dir: Path) -> None:
    """40.80 + 14.94 + 12.00 = 67.74 in cash receipts on the Visa-less side."""
    result = parse_receipts_dir(receipts_dir)
    total = sum(t.amount for t in result.transactions)
    assert total == Decimal("67.74")
