"""Unit tests for the rule-based classifier."""

from datetime import date
from decimal import Decimal

from shoebox.domain.enums import (
    Category,
    Confidence,
    PaymentMethod,
    Source,
)
from shoebox.domain.ids import transaction_id
from shoebox.domain.models import ClassificationHint, Transaction
from shoebox.pipeline.classify import classify_all, classify_one


def _txn(merchant: str, amount: str = "10.00", source: Source = Source.VISA) -> Transaction:
    """Helper to make a minimally-populated Transaction for testing."""
    d = date(2025, 1, 15)
    a = Decimal(amount)
    return Transaction(
        id=transaction_id(d, a, merchant, source),
        date=d,
        amount=a,
        merchant=merchant,
        source=source,
        source_ref="test:1",
        payment_method=PaymentMethod.CARD,
    )


def test_user_override_is_never_undone() -> None:
    t = _txn("PETCO #4521").model_copy(
        update={
            "user_overridden": True,
            "category": Category.BUSINESS_EXPENSE,
            "classification_reasons": ("user said so",),
        }
    )
    result = classify_one(t)
    assert result.user_overridden is True
    assert result.category == Category.BUSINESS_EXPENSE
    assert result.classification_reasons == ("user said so",)


def test_negative_amount_is_classified_as_refund() -> None:
    """Adobe refund (-$40) and Staples toner return (-$32.49)."""
    t = _txn("ADOBE *CREATIVE CL", amount="-40.00")
    result = classify_one(t)
    assert result.category == Category.REFUND
    assert result.classification_confidence == Confidence.HIGH


def test_petco_is_classified_personal_via_vendor_rule() -> None:
    result = classify_one(_txn("PETCO #4521", amount="47.83"))
    assert result.category == Category.PERSONAL
    assert any("pet store" in r.lower() for r in result.classification_reasons)


def test_netflix_is_classified_personal_via_vendor_rule() -> None:
    result = classify_one(_txn("NETFLIX.COM", amount="16.99"))
    assert result.category == Category.PERSONAL


def test_adobe_is_classified_business_via_whitelist() -> None:
    result = classify_one(_txn("ADOBE *CREATIVE CL", amount="74.99"))
    assert result.category == Category.BUSINESS_EXPENSE
    assert result.classification_confidence == Confidence.HIGH


def test_notes_hint_overrides_default_classification() -> None:
    """Even a brand-new vendor flagged by notes gets the right classification."""
    t = _txn("UBER EATS *MTL", amount="22.00")
    hints = (
        ClassificationHint(
            merchant_keyword="uber eats",
            suggested_category=Category.PERSONAL,
            reason="lunch I bought myself",
        ),
    )
    result = classify_one(t, hints=hints)
    assert result.category == Category.PERSONAL
    assert any("notes.txt" in r for r in result.classification_reasons)


def test_notes_hint_takes_precedence_over_vendor_rule() -> None:
    """Suppose the freelancer marks a typically-business vendor as personal."""
    t = _txn("ADOBE *CREATIVE CL", amount="74.99")
    hints = (
        ClassificationHint(
            merchant_keyword="adobe",
            suggested_category=Category.PERSONAL,
            reason="this Adobe charge was for a personal project",
        ),
    )
    result = classify_one(t, hints=hints)
    assert result.category == Category.PERSONAL


def test_unknown_vendor_falls_to_unclassified() -> None:
    result = classify_one(_txn("MYSTERY VENDOR ZZZ"))
    assert result.category == Category.UNCLASSIFIED
    assert result.classification_confidence == Confidence.LOW


def test_cash_receipt_defaults_to_business() -> None:
    t = _txn("UNKNOWN MERCHANT", source=Source.RECEIPT)
    result = classify_one(t)
    assert result.category == Category.BUSINESS_EXPENSE
    assert any("cash receipts" in r.lower() for r in result.classification_reasons)


def test_classify_all_preserves_input_order() -> None:
    txns = [
        _txn("ADOBE", amount="74.99"),
        _txn("PETCO", amount="47.83"),
        _txn("GOOGLE *WORKSPACE", amount="8.28"),
    ]
    result = classify_all(txns)
    assert [r.merchant for r in result] == ["ADOBE", "PETCO", "GOOGLE *WORKSPACE"]


def test_classifier_is_pure_no_mutation() -> None:
    """classify_one returns a new Transaction; the original is untouched."""
    t = _txn("ADOBE *CREATIVE CL", amount="74.99")
    result = classify_one(t)
    assert result is not t
    assert t.category == Category.UNCLASSIFIED  # input untouched
    assert result.category == Category.BUSINESS_EXPENSE


def test_petco_with_notes_hint_uses_hint_reason() -> None:
    """When both a vendor rule and a notes hint match, the notes hint wins
    because it carries more specific context (Baxter the dog)."""
    t = _txn("PETCO #4521", amount="47.83")
    hints = (
        ClassificationHint(
            merchant_keyword="petco",
            suggested_category=Category.PERSONAL,
            reason="petco charge was dog food for baxter lol",
        ),
    )
    result = classify_one(t, hints=hints)
    assert result.category == Category.PERSONAL
    assert any("baxter" in r.lower() for r in result.classification_reasons)
