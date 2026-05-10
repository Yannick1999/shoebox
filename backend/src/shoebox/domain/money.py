"""Money handling. Decimal-only — float is forbidden in this codebase."""

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Annotated

from pydantic import Field

TWO_PLACES = Decimal("0.01")

Money = Annotated[
    Decimal,
    Field(max_digits=12, decimal_places=2),
]

# Unicode dash characters that may appear in PDFs. The Visa statement uses
# U+2013 EN DASH (–) for refunds; we normalize them all to ASCII '-'.
_DASH_CHARS = (
    "‐"  # HYPHEN
    "‑"  # NON-BREAKING HYPHEN
    "‒"  # FIGURE DASH
    "–"  # EN DASH
    "—"  # EM DASH
    "―"  # HORIZONTAL BAR
    "−"  # MINUS SIGN
)
_DASH_TRANSLATE = str.maketrans({c: "-" for c in _DASH_CHARS})


def quantize_money(d: Decimal) -> Decimal:
    """Round to 2 decimal places using banker's rounding."""
    return d.quantize(TWO_PLACES, rounding=ROUND_HALF_EVEN)


def parse_money(raw: str | Decimal | int | float) -> Decimal:
    """Tolerant money parser for fr-CA / en-CA receipts and statements.

    Handles:
      - leading or trailing currency symbols ($, CAD, USD)
      - unicode dashes (en-dash, em-dash, minus-sign) for negatives
      - parentheses for negatives  '(99.00)' -> -99.00
      - fr-CA comma decimals       '1 234,56' -> 1234.56
      - en-CA dot decimals         '1,234.56' -> 1234.56
      - non-breaking spaces and regular spaces as thousand separators

    Always returns a Decimal quantized to 2 places.
    Raises InvalidOperation on input it cannot parse.
    """
    if isinstance(raw, Decimal):
        return quantize_money(raw)
    if isinstance(raw, (int, float)):
        # int is fine; float we accept only because openpyxl returns floats for
        # numeric cells. We immediately quantize to 2 places.
        return quantize_money(Decimal(str(raw)))

    s = str(raw).strip()
    if not s:
        raise InvalidOperation(f"empty money string: {raw!r}")

    # Normalize unicode dashes to ASCII '-'
    s = s.translate(_DASH_TRANSLATE)
    # Normalize non-breaking spaces and remove currency markers
    s = s.replace(" ", " ").replace("$", "").replace("CAD", "").replace("USD", "")
    s = s.strip()

    # Parentheses around the whole token = negative
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1].strip()

    # Leading sign
    if s.startswith("-"):
        negative = not negative
        s = s[1:].strip()
    elif s.startswith("+"):
        s = s[1:].strip()

    # Decimal-separator detection.
    has_dot = "." in s
    has_comma = "," in s
    if has_dot and has_comma:
        # The rightmost separator is the decimal one. The other is thousands.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif has_comma:
        # If there is exactly one comma followed by 1-2 digits, treat it as decimal.
        # Otherwise (rare), treat all commas as thousand separators.
        last_comma = s.rfind(",")
        decimals_after = len(s) - last_comma - 1
        if 1 <= decimals_after <= 2 and s.count(",") == 1:
            s = s.replace(" ", "").replace(",", ".")
        else:
            s = s.replace(",", "").replace(" ", "")
    else:
        s = s.replace(" ", "")

    try:
        value = Decimal(s)
    except InvalidOperation as e:
        raise InvalidOperation(f"could not parse money: {raw!r}") from e

    return quantize_money(-value if negative else value)
