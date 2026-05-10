"""Tests for the tolerant money parser.

The Visa statement contains unicode en-dashes (U+2013) for refunds, the xlsx
contains floats from Excel, the OCR'd receipts mix fr-CA and en-CA formatting.
This test suite documents every shape we expect to handle.
"""

from decimal import Decimal, InvalidOperation

import pytest

from shoebox.domain.money import parse_money, quantize_money


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Visa-style en-CA
        ("$74.99", Decimal("74.99")),
        ("$8.28", Decimal("8.28")),
        ("$1,234.56", Decimal("1234.56")),
        # Visa-style negatives with U+2013 EN DASH
        ("–$40.00", Decimal("-40.00")),
        ("–$32.49", Decimal("-32.49")),
        # ASCII negatives
        ("-$40.00", Decimal("-40.00")),
        ("$-40.00", Decimal("-40.00")),
        # U+2212 MINUS SIGN
        ("−$5.00", Decimal("-5.00")),
        # fr-CA receipts (Bureau en Gros, Jean Coutu, parking)
        ("40,80 $", Decimal("40.80")),
        ("14,94 $", Decimal("14.94")),
        ("12,00 $", Decimal("12.00")),
        # fr-CA with non-breaking space
        ("1 234,56 $", Decimal("1234.56")),
        # Parentheses for negatives
        ("(99.00)", Decimal("-99.00")),
        ("($40.00)", Decimal("-40.00")),
        # Currency code prefixes
        ("CAD 12.00", Decimal("12.00")),
        ("USD 100.50", Decimal("100.50")),
        # Plain numerics (Excel)
        ("3500.0", Decimal("3500.00")),
        ("1750", Decimal("1750.00")),
        # Whitespace tolerance
        ("  $40.80  ", Decimal("40.80")),
        # Single-comma small decimals (fr-CA receipts)
        ("0,99", Decimal("0.99")),
        # Large amount with thousand separator and decimal
        ("$13,166.00", Decimal("13166.00")),
    ],
)
def test_parse_money_cases(raw: str, expected: Decimal) -> None:
    assert parse_money(raw) == expected


@pytest.mark.parametrize(
    "raw_value",
    [3500.0, 1750, 47.83, Decimal("100.00")],
)
def test_parse_money_accepts_native_numerics(raw_value: int | float | Decimal) -> None:
    result = parse_money(raw_value)
    assert isinstance(result, Decimal)
    assert result == quantize_money(Decimal(str(raw_value)))


@pytest.mark.parametrize("bad", ["", "   ", "not a number", "$$$", "abc.def"])
def test_parse_money_rejects_garbage(bad: str) -> None:
    with pytest.raises(InvalidOperation):
        parse_money(bad)


def test_parse_money_always_two_decimals() -> None:
    """Result is always quantized to 2 places — no $13,166.0000000003 precision drift."""
    assert parse_money("100").as_tuple().exponent == -2
    assert parse_money("100.5").as_tuple().exponent == -2
    assert parse_money("100.123").as_tuple().exponent == -2
