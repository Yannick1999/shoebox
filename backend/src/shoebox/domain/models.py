"""Pydantic models — the lingua franca of the pipeline.

All models are immutable (`frozen=True`) and reject unknown fields
(`extra="forbid"`) so that schema drift surfaces immediately during dev.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from shoebox.domain.enums import (
    AnomalyKind,
    Category,
    Confidence,
    InvoiceStatus,
    PaymentMethod,
    Severity,
    Source,
)
from shoebox.domain.money import Money


class DomainModel(BaseModel):
    """Base for every domain model. Centralizes config."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        populate_by_name=True,
    )


class Transaction(DomainModel):
    """A single financial movement, observed on a card statement or a receipt."""

    id: str
    date: date
    amount: Money
    currency: Literal["CAD", "USD"] = "CAD"
    merchant: str
    description: str = ""

    source: Source
    source_ref: str = Field(
        description="Origin file path or row index — for traceability."
    )
    payment_method: PaymentMethod = PaymentMethod.UNKNOWN

    category: Category = Category.UNCLASSIFIED
    classification_confidence: Confidence = Confidence.LOW
    classification_reasons: tuple[str, ...] = ()
    user_overridden: bool = False

    flags: tuple[str, ...] = ()

    @computed_field
    @property
    def is_business(self) -> bool:
        return self.category in {Category.BUSINESS_EXPENSE, Category.BUSINESS_INCOME}

    @computed_field
    @property
    def is_refund(self) -> bool:
        return self.amount < 0


class Invoice(DomainModel):
    """An invoice issued to a client."""

    id: str
    client: str
    description: str
    amount: Money
    date_sent: date
    date_paid: date | None = None
    status: InvoiceStatus

    raw_date_sent: str = Field(
        description="Original date string from the spreadsheet, kept for audit."
    )
    raw_date_paid: str | None = None


class Anomaly(DomainModel):
    """A finding to surface in the report — a duplicate, a refund, etc."""

    id: str
    kind: AnomalyKind
    severity: Severity
    title: str
    message: str
    references: tuple[str, ...] = Field(
        default=(), description="Transaction or invoice IDs related to this anomaly."
    )
    suggested_action: str | None = None


class Todo(DomainModel):
    """An action item, either auto-generated or extracted from notes."""

    text: str
    source: Literal["notes", "auto_generated"]
    deadline: date | None = None


class ClassificationHint(DomainModel):
    """A merchant -> category suggestion extracted from human-written notes.

    The classifier uses these as a high-confidence oracle — they're more
    reliable than any keyword-based rule because the freelancer wrote them.
    """

    merchant_keyword: str = Field(
        description="Case-insensitive substring to match against a transaction's merchant."
    )
    suggested_category: Category
    reason: str = Field(description="The original note line, kept for traceability.")


class NotesAnalysis(DomainModel):
    """Structured extraction from notes.txt — todos plus classification hints."""

    todos: tuple[Todo, ...] = ()
    classification_hints: tuple[ClassificationHint, ...] = ()
    raw_text: str = ""


class ReceiptParseResult(DomainModel):
    """Outcome of running the OCR pipeline against a directory of images."""

    transactions: tuple[Transaction, ...] = ()
    anomalies: tuple[Anomaly, ...] = ()


class BottomLine(DomainModel):
    """The headline numbers."""

    revenue_paid: Money
    revenue_outstanding: Money
    expenses_business: Money
    expenses_personal_on_card: Money
    expenses_cash: Money
    refunds_received: Money
    net_profit: Money


class SourceFile(DomainModel):
    """Provenance metadata for an input file."""

    path: str
    kind: Literal["pdf", "xlsx", "txt", "image", "unknown"]
    bytes_size: int
    note: str | None = None


class Report(DomainModel):
    """The consolidated output of the pipeline.

    `today` and `generated_at` are both supplied by the caller (API layer) so
    that the pipeline itself remains pure: same input + same clock -> same Report.

    - `today` is the as-of date used by the outstanding-invoice detector and any
      UI element that displays "N days late". The demo path pins it to the end
      of the period being analyzed so the lateness numbers stay meaningful.
    - `generated_at` is when the pipeline actually ran. It is informational and
      used only for the report footer; it never affects derived values.
    """

    period: str
    today: date
    generated_at: datetime

    bottom_line: BottomLine
    transactions: tuple[Transaction, ...]
    invoices: tuple[Invoice, ...]
    outstanding_invoices: tuple[Invoice, ...]
    anomalies: tuple[Anomaly, ...]
    todos: tuple[Todo, ...]
    sources: tuple[SourceFile, ...]

    @classmethod
    def build(
        cls,
        *,
        period: str,
        today: date,
        generated_at: datetime,
        bottom_line: BottomLine,
        transactions: list[Transaction],
        invoices: list[Invoice],
        outstanding_invoices: list[Invoice],
        anomalies: list[Anomaly],
        todos: list[Todo],
        sources: list[SourceFile],
    ) -> Report:
        """Build a Report with all collections sorted for deterministic JSON output."""
        return cls(
            period=period,
            today=today,
            generated_at=generated_at,
            bottom_line=bottom_line,
            transactions=tuple(sorted(transactions, key=lambda t: (t.date, t.id))),
            invoices=tuple(sorted(invoices, key=lambda i: (i.date_sent, i.id))),
            outstanding_invoices=tuple(
                sorted(outstanding_invoices, key=lambda i: (i.date_sent, i.id))
            ),
            anomalies=tuple(sorted(anomalies, key=lambda a: a.id)),
            todos=tuple(todos),  # preserve note order
            sources=tuple(sorted(sources, key=lambda s: s.path)),
        )

    def transaction_by_id(self, txn_id: str) -> Transaction | None:
        for t in self.transactions:
            if t.id == txn_id:
                return t
        return None

    def invoice_by_id(self, inv_id: str) -> Invoice | None:
        for i in self.invoices:
            if i.id == inv_id:
                return i
        return None
