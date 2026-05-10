"""Enumerations used across the domain layer.

All enums are str-based so they serialize cleanly to JSON and can be used
directly in OpenAPI schemas.
"""

from enum import StrEnum


class Source(StrEnum):
    """Where a transaction was observed."""

    VISA = "visa"
    RECEIPT = "receipt"
    INVOICE = "invoice"
    NOTE = "note"


class Category(StrEnum):
    """How a transaction is classified for accounting purposes."""

    UNCLASSIFIED = "unclassified"
    BUSINESS_EXPENSE = "business_expense"
    BUSINESS_INCOME = "business_income"
    PERSONAL = "personal"
    REFUND = "refund"


class Confidence(StrEnum):
    """Confidence level for OCR or classification results."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNUSABLE = "unusable"


class PaymentMethod(StrEnum):
    """How a transaction was paid."""

    CARD = "card"
    CASH = "cash"
    ETRANSFER = "etransfer"
    UNKNOWN = "unknown"


class InvoiceStatus(StrEnum):
    """Whether an invoice has been collected."""

    PAID = "paid"
    OUTSTANDING = "outstanding"


class AnomalyKind(StrEnum):
    """Categories of issues the pipeline can surface to the freelancer."""

    PERSONAL_ON_BUSINESS_CARD = "personal_on_business_card"
    DUPLICATE_CHARGE = "duplicate_charge"
    REFUND_DETECTED = "refund_detected"
    NON_RECEIPT_FILE = "non_receipt_file"
    LOW_OCR_CONFIDENCE = "low_ocr_confidence"
    DATE_PARSE_WARNING = "date_parse_warning"
    OUTSTANDING_INVOICE = "outstanding_invoice"
    SUBSCRIPTION_DETECTED = "subscription_detected"


class Severity(StrEnum):
    """Visual weight for an anomaly in the UI."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
