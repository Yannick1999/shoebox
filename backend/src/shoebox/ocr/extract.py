"""Extract structured fields from OCR text.

The Tesseract output is messy: there are decorations like '**TOTAL: $12.00**',
sub-totals labelled the same way as totals, and noise text on photographed
receipts. We use a candidate-with-scoring approach rather than a single regex,
so that 'TOTAL $14.94' beats 'Sous-total $12.99' on the Jean Coutu receipt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

from dateutil import parser as dateutil_parser

from shoebox.domain.money import parse_money

# Numeric token: digits with optional thousand separators and decimal.
_AMOUNT_RE = r"[\d][\d ,. ]*[\d]"

# Match "TOTAL" optionally preceded by GRAND, then an amount on the same line.
# We tolerate decorations like '**TOTAL: $12.00**' or '*KTOTAL: $12.00*' where
# the OCR mis-read the leading asterisks of the parking receipt.
_TOTAL_RE = re.compile(
    r"(?:GRAND\s+)?TOTAL\b[^\n]*?\$?\s*(" + _AMOUNT_RE + r")\s*\$?",
    re.IGNORECASE,
)

# Words that, if they appear on the same line as a "TOTAL" match, mean it's NOT
# the actual total — penalize candidates from those lines.
_NEGATIVE_KEYWORDS = (
    "sous-total", "sous total", "subtotal", "sub-total",
    "comptant", "monnaie", "rendu", "change",
    "tps", "tvq", "gst", "hst", "tip", "pourboire",
)


@dataclass(frozen=True, slots=True)
class TotalCandidate:
    value: Decimal
    score: int
    line: str


@dataclass(frozen=True, slots=True)
class ReceiptExtraction:
    """The structured information we managed to extract from one OCR text."""

    merchant: str | None = None
    date: date | None = None
    total: Decimal | None = None
    total_alternatives: tuple[Decimal, ...] = ()
    flags: tuple[str, ...] = field(default_factory=tuple)
    raw_text: str = ""

    @property
    def is_receipt_like(self) -> bool:
        """True if the OCR text contains enough markers to plausibly be a receipt."""
        return self.total is not None or self.date is not None


def extract(text: str) -> ReceiptExtraction:
    """Pull merchant, date and total from OCR text. Never raises."""
    flags: list[str] = []

    merchant = _extract_merchant(text)
    extracted_date = _extract_date(text)
    total, alternatives = _extract_total(text)

    if total is None:
        flags.append("total_not_found")
    elif alternatives:
        # If the runner-up score was close, surface the ambiguity to the UI.
        flags.append("total_ambiguous")

    if extracted_date is None:
        flags.append("date_not_found")

    if merchant is None:
        flags.append("merchant_not_found")

    return ReceiptExtraction(
        merchant=merchant,
        date=extracted_date,
        total=total,
        total_alternatives=tuple(alternatives),
        flags=tuple(flags),
        raw_text=text,
    )


def _extract_merchant(text: str) -> str | None:
    """First non-trivial line of OCR is almost always the business name."""
    for raw in text.splitlines():
        line = raw.strip()
        # Strip OCR decorations like '*' that bracket the parking title.
        clean = re.sub(r"^[*\s\-=_<>]+|[*\s\-=_<>]+$", "", line)
        if len(clean) >= 3 and any(c.isalpha() for c in clean):
            return clean
    return None


def _extract_date(text: str) -> date | None:
    """Use dateutil with fuzzy matching, dayfirst=True for Quebec format."""
    # Common explicit patterns first — more accurate than fuzzy on noisy text.
    date_patterns = [
        r"\b(\d{2}/\d{2}/\d{4})\b",   # 22/01/2025
        r"\b(\d{4}-\d{2}-\d{2})\b",   # ISO
        r"\b(\d{2}-\d{2}-\d{4})\b",
    ]
    for pattern in date_patterns:
        for m in re.finditer(pattern, text):
            try:
                return dateutil_parser.parse(m.group(1), dayfirst=True).date()
            except (ValueError, TypeError):
                continue

    # Fall back to fuzzy parse on the whole text (best-effort).
    try:
        # fuzzy=True swallows surrounding noise, but dateutil will sometimes pick
        # up '11:42' as a time. We restrict to lines mentioning 'Date'.
        for line in text.splitlines():
            if "date" in line.lower():
                return dateutil_parser.parse(line, dayfirst=True, fuzzy=True).date()
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def _extract_total(text: str) -> tuple[Decimal | None, list[Decimal]]:
    """Find the most plausible TOTAL value, with alternatives.

    Returns (best, alternatives). Alternatives are returned only when at least
    one other candidate scored close to the winner.
    """
    candidates = _score_total_candidates(text)
    if not candidates:
        return None, []
    candidates.sort(key=lambda c: -c.score)
    best = candidates[0]

    # Alternatives = everyone within 30 points of the winner, distinct values.
    alternatives: list[Decimal] = []
    for c in candidates[1:]:
        if c.score >= best.score - 30 and c.value != best.value and c.value not in alternatives:
            alternatives.append(c.value)

    return best.value, alternatives


def _score_total_candidates(text: str) -> list[TotalCandidate]:
    """Find every 'TOTAL ... <amount>' shape in the text and score it."""
    candidates: list[TotalCandidate] = []

    for m in _TOTAL_RE.finditer(text):
        line = _line_around(text, m.start())
        try:
            value = parse_money(m.group(1))
        except (InvalidOperation, ValueError):
            continue

        score = 100
        line_lower = line.lower()
        for negative in _NEGATIVE_KEYWORDS:
            if negative in line_lower:
                score -= 60
                break

        # Strong boost when the line is exactly 'TOTAL ...' (no qualifier).
        looks_like_total_line = (
            re.search(r"^[\s*]*total\b", line_lower)
            or re.search(r"\btotal\s*:?\s*\$?", line_lower)
        )
        if looks_like_total_line and not any(neg in line_lower for neg in _NEGATIVE_KEYWORDS):
            score += 30

        candidates.append(TotalCandidate(value=value, score=score, line=line))

    return candidates


def _line_around(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return text[start:] if end == -1 else text[start:end]
