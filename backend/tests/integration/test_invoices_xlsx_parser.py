"""Integration tests for the invoices xlsx parser against the bundled demo data."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from shoebox.domain.enums import InvoiceStatus
from shoebox.pipeline.parsers.invoices_xlsx import parse_invoices_xlsx


def test_parses_all_9_invoices(invoices_xlsx: Path) -> None:
    """The sheet has 9 real rows followed by ~700 blank ones we must skip."""
    invoices = parse_invoices_xlsx(invoices_xlsx)
    assert len(invoices) == 9


def test_seven_paid_two_outstanding(invoices_xlsx: Path) -> None:
    """Notes.txt confirms GreenLoop milestone 2 + Atelier Nomade are unpaid."""
    invoices = parse_invoices_xlsx(invoices_xlsx)
    paid = [i for i in invoices if i.status == InvoiceStatus.PAID]
    outstanding = [i for i in invoices if i.status == InvoiceStatus.OUTSTANDING]
    assert len(paid) == 7
    assert len(outstanding) == 2


def test_outstanding_clients(invoices_xlsx: Path) -> None:
    invoices = parse_invoices_xlsx(invoices_xlsx)
    outstanding_clients = {i.client for i in invoices if i.status == InvoiceStatus.OUTSTANDING}
    assert outstanding_clients == {"GreenLoop Technologies", "Atelier Nomade"}


def test_total_revenue_paid(invoices_xlsx: Path) -> None:
    """3 × $3500 BrightPath + 2 × $600 Nonna's + $1750 GreenLoop M1 + $800 Bloom = $14250."""
    invoices = parse_invoices_xlsx(invoices_xlsx)
    paid_total = sum(i.amount for i in invoices if i.status == InvoiceStatus.PAID)
    assert paid_total == Decimal("14250.00")


def test_total_outstanding(invoices_xlsx: Path) -> None:
    """$1750 GreenLoop M2 + $1500 Atelier Nomade = $3250."""
    invoices = parse_invoices_xlsx(invoices_xlsx)
    outstanding_total = sum(
        i.amount for i in invoices if i.status == InvoiceStatus.OUTSTANDING
    )
    assert outstanding_total == Decimal("3250.00")


def test_handles_all_5_date_formats(invoices_xlsx: Path) -> None:
    """The sheet contains: '1/5/2025', 'Jan 18, 25', 'February 15, 2025',
    'Mar 28 - 2025', '3/18/25', etc. All must parse to a date."""
    invoices = parse_invoices_xlsx(invoices_xlsx)
    assert all(isinstance(i.date_sent, date) for i in invoices)
    paid_invoices = [i for i in invoices if i.date_paid is not None]
    assert all(isinstance(i.date_paid, date) for i in paid_invoices)


def test_raw_date_strings_preserved_for_audit(invoices_xlsx: Path) -> None:
    """Audit trail: we keep the original cell text alongside the parsed date.

    Date Sent uses numeric formats ('1/5/2025', '3/18/25').
    Date Paid uses the messy free-form formats ('Jan 18, 25', 'February 15, 2025',
    'Mar 28 - 2025', etc.) — those are the ones that actually exercise the parser.
    """
    invoices = parse_invoices_xlsx(invoices_xlsx)
    paid_raws = {i.raw_date_paid for i in invoices if i.raw_date_paid}
    # The four messiest formats present in Date Paid:
    assert any(r == "Jan 18, 25" for r in paid_raws)
    assert any(r == "February 15, 2025" for r in paid_raws)
    assert any(r == "Mar 28 - 2025" for r in paid_raws)
    assert any(r == "Jan 30 2025" for r in paid_raws)


def test_brightpath_january_invoice_specifics(invoices_xlsx: Path) -> None:
    invoices = parse_invoices_xlsx(invoices_xlsx)
    bp_jan = next(
        i for i in invoices
        if i.client == "BrightPath Marketing"
        and "January" in i.description
    )
    assert bp_jan.amount == Decimal("3500.00")
    assert bp_jan.date_sent == date(2025, 1, 5)  # 1/5/2025 is M/D/Y
    assert bp_jan.date_paid == date(2025, 1, 18)
    assert bp_jan.status == InvoiceStatus.PAID


def test_atelier_nomade_outstanding(invoices_xlsx: Path) -> None:
    invoices = parse_invoices_xlsx(invoices_xlsx)
    atelier = next(i for i in invoices if i.client == "Atelier Nomade")
    assert atelier.amount == Decimal("1500.00")
    assert atelier.date_sent == date(2025, 3, 22)
    assert atelier.date_paid is None
    assert atelier.status == InvoiceStatus.OUTSTANDING


def test_parser_is_deterministic(invoices_xlsx: Path) -> None:
    a = parse_invoices_xlsx(invoices_xlsx)
    b = parse_invoices_xlsx(invoices_xlsx)
    assert [i.model_dump() for i in a] == [i.model_dump() for i in b]
