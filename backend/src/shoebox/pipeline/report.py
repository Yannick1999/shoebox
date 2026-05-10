"""Aggregate classified transactions and invoices into a BottomLine.

All arithmetic is Decimal-only. We never use float, even when computing ratios.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from shoebox.domain.enums import Category, InvoiceStatus, Source
from shoebox.domain.models import BottomLine, Invoice, Transaction
from shoebox.domain.money import quantize_money


def compute_bottom_line(
    transactions: Iterable[Transaction],
    invoices: Iterable[Invoice],
) -> BottomLine:
    """Build the headline numbers from classified transactions + parsed invoices."""
    txns = list(transactions)
    invs = list(invoices)

    # Skip receipts already matched to a Visa charge (avoid double-counting).
    real = [t for t in txns if "matched_to_visa" not in t.flags]

    revenue_paid = sum(
        (i.amount for i in invs if i.status == InvoiceStatus.PAID),
        Decimal("0"),
    )
    revenue_outstanding = sum(
        (i.amount for i in invs if i.status == InvoiceStatus.OUTSTANDING),
        Decimal("0"),
    )

    expenses_business_card = sum(
        (t.amount for t in real
         if t.category == Category.BUSINESS_EXPENSE
         and t.source == Source.VISA
         and t.amount > 0),
        Decimal("0"),
    )
    expenses_cash = sum(
        (t.amount for t in real
         if t.category == Category.BUSINESS_EXPENSE
         and t.source == Source.RECEIPT
         and t.amount > 0),
        Decimal("0"),
    )
    expenses_personal_on_card = sum(
        (t.amount for t in real
         if t.category == Category.PERSONAL and t.amount > 0),
        Decimal("0"),
    )
    refunds_received = sum(
        (-t.amount for t in real if t.category == Category.REFUND),
        Decimal("0"),
    )

    expenses_business = (
        expenses_business_card + expenses_cash - refunds_received
    )
    net_profit = revenue_paid - expenses_business

    return BottomLine(
        revenue_paid=quantize_money(revenue_paid),
        revenue_outstanding=quantize_money(revenue_outstanding),
        expenses_business=quantize_money(expenses_business),
        expenses_personal_on_card=quantize_money(expenses_personal_on_card),
        expenses_cash=quantize_money(expenses_cash),
        refunds_received=quantize_money(refunds_received),
        net_profit=quantize_money(net_profit),
    )
