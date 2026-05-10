"""Tests for content-addressed ID generation.

The whole pipeline's determinism depends on these being stable.
"""

from datetime import date
from decimal import Decimal

from shoebox.domain.enums import Source
from shoebox.domain.ids import anomaly_id, content_hash, invoice_id, transaction_id


def test_content_hash_is_deterministic() -> None:
    h1 = content_hash("a", "b", 42, Decimal("12.34"), date(2025, 1, 1))
    h2 = content_hash("a", "b", 42, Decimal("12.34"), date(2025, 1, 1))
    assert h1 == h2


def test_content_hash_changes_with_input() -> None:
    h1 = content_hash("a", "b")
    h2 = content_hash("a", "c")
    assert h1 != h2


def test_content_hash_separator_resists_collisions() -> None:
    """Without a unit separator, ('ab', 'c') and ('a', 'bc') would collide."""
    assert content_hash("ab", "c") != content_hash("a", "bc")


def test_content_hash_returns_requested_length() -> None:
    assert len(content_hash("x", length=8)) == 8
    assert len(content_hash("x", length=16)) == 16
    assert len(content_hash("x", length=64)) == 64


def test_content_hash_decimal_canonical_form() -> None:
    """Decimal('12.30') and Decimal('12.30') hash the same; '12.3' might differ."""
    assert content_hash(Decimal("12.30")) == content_hash(Decimal("12.30"))
    # Decimal('12.30') vs '12.3' — they have different `.as_tuple()` so they hash differently,
    # which is intentional: the pipeline should always quantize first.
    assert content_hash(Decimal("12.30")) != content_hash(Decimal("12.3"))


def test_content_hash_enum_uses_value() -> None:
    h_enum = content_hash(Source.VISA)
    h_str = content_hash("visa")
    assert h_enum == h_str


def test_transaction_id_is_stable() -> None:
    args = (date(2025, 1, 23), Decimal("47.83"), "PETCO #4521", Source.VISA)
    assert transaction_id(*args) == transaction_id(*args)


def test_transaction_id_normalizes_merchant_case_and_whitespace() -> None:
    a = transaction_id(date(2025, 1, 23), Decimal("47.83"), "PETCO #4521", Source.VISA)
    b = transaction_id(date(2025, 1, 23), Decimal("47.83"), "  petco #4521  ", Source.VISA)
    assert a == b


def test_invoice_id_is_stable() -> None:
    args = ("GreenLoop Technologies", date(2025, 3, 15), Decimal("1750.00"))
    assert invoice_id(*args) == invoice_id(*args)


def test_anomaly_id_uses_kind_and_refs() -> None:
    from shoebox.domain.enums import AnomalyKind

    a = anomaly_id(AnomalyKind.DUPLICATE_CHARGE, "txn_1", "txn_2")
    b = anomaly_id(AnomalyKind.DUPLICATE_CHARGE, "txn_1", "txn_2")
    c = anomaly_id(AnomalyKind.DUPLICATE_CHARGE, "txn_2", "txn_1")
    assert a == b
    # Order of refs matters — different ordering, different id (intentional).
    assert a != c
