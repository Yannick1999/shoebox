"""Rule-based classifier for transactions.

The classifier decides whether a transaction is a business expense, a personal
charge that ended up on the business card, or a refund. The order of precedence:

  1. User override (highest priority — never silently undone by automation).
  2. Negative amount -> REFUND, regardless of merchant.
  3. ClassificationHint from notes.txt -> the freelancer's own oracle.
  4. Vendor blacklist (e.g. PETCO, NETFLIX) -> PERSONAL.
  5. Vendor whitelist (Adobe, Canva, Shopify, Google Workspace ...) -> BUSINESS_EXPENSE.
  6. Receipts (cash) default to BUSINESS_EXPENSE — notes confirm receipts/ is for biz.
  7. Otherwise -> UNCLASSIFIED with low confidence.

Every decision carries a reason string so the UI can show "why" on hover.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from shoebox.domain.enums import Category, Confidence, Source
from shoebox.domain.models import ClassificationHint, Transaction


@dataclass(frozen=True, slots=True)
class _VendorRule:
    keyword: str         # uppercase substring to look for in the merchant
    category: Category
    reason: str
    confidence: Confidence


# Vendors we have high confidence are business by default. The list is kept
# small and obvious — anything unknown stays UNCLASSIFIED rather than being
# guessed.
_BUSINESS_RULES: tuple[_VendorRule, ...] = (
    _VendorRule("ADOBE", Category.BUSINESS_EXPENSE, "creative tools (Adobe Creative Cloud)", Confidence.HIGH),
    _VendorRule("CANVA", Category.BUSINESS_EXPENSE, "creative tools (Canva)", Confidence.HIGH),
    _VendorRule("SHOPIFY", Category.BUSINESS_EXPENSE, "e-commerce platform (Shopify)", Confidence.HIGH),
    _VendorRule("GOOGLE", Category.BUSINESS_EXPENSE, "Google Workspace subscription", Confidence.HIGH),
    _VendorRule("NAMECHEAP", Category.BUSINESS_EXPENSE, "domain registrar", Confidence.HIGH),
    _VendorRule("STAPLES", Category.BUSINESS_EXPENSE, "office supplies (Staples)", Confidence.HIGH),
    _VendorRule("AMAZON.CA *OFFICE", Category.BUSINESS_EXPENSE, "office supplies (Amazon)", Confidence.HIGH),
    _VendorRule("POSTES CANADA", Category.BUSINESS_EXPENSE, "shipping (Postes Canada)", Confidence.HIGH),
    _VendorRule("VRBO COWORKING", Category.BUSINESS_EXPENSE, "coworking space rental", Confidence.HIGH),
    _VendorRule("WAYMO BUSINESS", Category.BUSINESS_EXPENSE, "business transport", Confidence.HIGH),
    _VendorRule("BUREAU EN GROS", Category.BUSINESS_EXPENSE, "office supplies (Bureau en Gros)", Confidence.HIGH),
    _VendorRule("STATIONNEMENT", Category.BUSINESS_EXPENSE, "parking (client meeting / errand)", Confidence.MEDIUM),
    _VendorRule("CAFE MYRIADE", Category.BUSINESS_EXPENSE, "client meeting (cafe)", Confidence.MEDIUM),
    _VendorRule("LE PETIT DEP", Category.BUSINESS_EXPENSE, "client meeting (cafe)", Confidence.MEDIUM),
    _VendorRule("JEAN COUTU", Category.BUSINESS_EXPENSE, "office supplies bought at pharmacy (printer paper)", Confidence.MEDIUM),
    _VendorRule("CHEN", Category.BUSINESS_EXPENSE, "art supplies (handwritten receipt)", Confidence.MEDIUM),
)

# Vendors we are confident are personal. Notes.txt also flags PETCO and
# NETFLIX, so they're double-covered, but keeping them here makes the
# classifier robust even if the notes file is missing.
_PERSONAL_RULES: tuple[_VendorRule, ...] = (
    _VendorRule("PETCO", Category.PERSONAL, "pet store (personal expense)", Confidence.HIGH),
    _VendorRule("PETSMART", Category.PERSONAL, "pet store (personal expense)", Confidence.HIGH),
    _VendorRule("NETFLIX", Category.PERSONAL, "streaming subscription (personal)", Confidence.HIGH),
    _VendorRule("DISNEY", Category.PERSONAL, "streaming subscription (personal)", Confidence.HIGH),
    _VendorRule("SPOTIFY", Category.PERSONAL, "streaming subscription (personal)", Confidence.HIGH),
)


def classify_all(
    transactions: Iterable[Transaction],
    *,
    hints: Iterable[ClassificationHint] = (),
) -> list[Transaction]:
    """Apply the classifier to every transaction. Pure function."""
    hint_list = tuple(hints)
    return [classify_one(t, hints=hint_list) for t in transactions]


def classify_one(
    txn: Transaction,
    *,
    hints: tuple[ClassificationHint, ...] = (),
) -> Transaction:
    """Return a new Transaction with category/confidence/reasons populated."""
    if txn.user_overridden:
        return txn  # the user has the final word

    if txn.amount < 0:
        return _with_classification(
            txn,
            category=Category.REFUND,
            confidence=Confidence.HIGH,
            reasons=("negative amount — refund or reversal",),
        )

    merchant_upper = txn.merchant.upper()

    # 1. Notes hints first — the freelancer's own oracle.
    for hint in hints:
        if hint.merchant_keyword.upper() in merchant_upper:
            return _with_classification(
                txn,
                category=hint.suggested_category,
                confidence=Confidence.HIGH,
                reasons=(f"notes.txt: {hint.reason}",),
            )

    # 2. Personal vendor rules.
    for rule in _PERSONAL_RULES:
        if rule.keyword in merchant_upper:
            return _with_classification(
                txn,
                category=rule.category,
                confidence=rule.confidence,
                reasons=(f"vendor rule: {rule.reason}",),
            )

    # 3. Business vendor rules.
    for rule in _BUSINESS_RULES:
        if rule.keyword in merchant_upper:
            return _with_classification(
                txn,
                category=rule.category,
                confidence=rule.confidence,
                reasons=(f"vendor rule: {rule.reason}",),
            )

    # 4. Cash receipts default to business — notes.txt says the receipts/
    #    folder is for business cash purchases.
    if txn.source == Source.RECEIPT:
        return _with_classification(
            txn,
            category=Category.BUSINESS_EXPENSE,
            confidence=Confidence.MEDIUM,
            reasons=("default for cash receipts (per notes.txt)",),
        )

    # 5. Default — unknown vendor on the business card.
    return _with_classification(
        txn,
        category=Category.UNCLASSIFIED,
        confidence=Confidence.LOW,
        reasons=("no rule matched — review manually",),
    )


def _with_classification(
    txn: Transaction,
    *,
    category: Category,
    confidence: Confidence,
    reasons: tuple[str, ...],
) -> Transaction:
    return txn.model_copy(
        update={
            "category": category,
            "classification_confidence": confidence,
            "classification_reasons": reasons,
        }
    )
