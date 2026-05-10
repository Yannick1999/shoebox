"""End-to-end pipeline orchestration.

`build_report` is a pure function: same inputs -> same Report, byte-for-byte.
Determinism rules in force:
  - Wall-clock time is injected via the `today` and `generated_at` parameters,
    never read from datetime.now() inside the pipeline.
  - All collections in the Report are sorted (Report.build does that).
  - All IDs are content-derived.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from shoebox.domain.enums import InvoiceStatus
from shoebox.domain.models import (
    Anomaly,
    Invoice,
    NotesAnalysis,
    ReceiptParseResult,
    Report,
    SourceFile,
    Transaction,
)
from shoebox.pipeline.classify import classify_all
from shoebox.pipeline.detect import (
    detect_duplicates,
    detect_outstanding_invoices,
    detect_personal_charges,
    detect_refunds,
)
from shoebox.pipeline.parsers.invoices_xlsx import parse_invoices_xlsx
from shoebox.pipeline.parsers.notes_txt import parse_notes_txt
from shoebox.pipeline.parsers.receipts_image import parse_receipts_dir
from shoebox.pipeline.parsers.visa_pdf import parse_visa_pdf
from shoebox.pipeline.reconcile import reconcile_receipts_against_visa
from shoebox.pipeline.report import compute_bottom_line


def build_report(
    *,
    visa_pdf: str | Path | None = None,
    invoices_xlsx: str | Path | None = None,
    notes_txt: str | Path | None = None,
    receipts_dir: str | Path | None = None,
    today: date,
    generated_at: datetime,
    period: str = "Q1 2025",
) -> Report:
    """Run all parsers, the classifier, the detectors, and assemble a Report."""
    visa_path = Path(visa_pdf) if visa_pdf else None
    invoices_path = Path(invoices_xlsx) if invoices_xlsx else None
    notes_path = Path(notes_txt) if notes_txt else None
    receipts_path = Path(receipts_dir) if receipts_dir else None

    # ── Parsing ───────────────────────────────────────────────────────────
    visa_txns: list[Transaction] = (
        parse_visa_pdf(visa_path) if visa_path and visa_path.exists() else []
    )
    invoices: list[Invoice] = (
        parse_invoices_xlsx(invoices_path)
        if invoices_path and invoices_path.exists()
        else []
    )
    notes = (
        parse_notes_txt(notes_path)
        if notes_path and notes_path.exists()
        else NotesAnalysis()
    )
    receipts = (
        parse_receipts_dir(receipts_path)
        if receipts_path and receipts_path.exists()
        else ReceiptParseResult()
    )

    # ── Classification ────────────────────────────────────────────────────
    raw_txns = list(visa_txns) + list(receipts.transactions)
    classified = classify_all(raw_txns, hints=notes.classification_hints)

    # ── Reconciliation (skip receipts that overlap with Visa) ─────────────
    classified = reconcile_receipts_against_visa(classified)

    # ── Detection ─────────────────────────────────────────────────────────
    anomalies: list[Anomaly] = []
    anomalies.extend(receipts.anomalies)
    anomalies.extend(detect_duplicates(classified))
    anomalies.extend(detect_refunds(classified))
    anomalies.extend(detect_personal_charges(classified))
    anomalies.extend(detect_outstanding_invoices(invoices, today=today))

    # ── Aggregation ───────────────────────────────────────────────────────
    bottom_line = compute_bottom_line(classified, invoices)
    outstanding = [i for i in invoices if i.status == InvoiceStatus.OUTSTANDING]
    sources = list(_describe_sources(visa_path, invoices_path, notes_path, receipts_path))

    return Report.build(
        period=period,
        today=today,
        generated_at=generated_at,
        bottom_line=bottom_line,
        transactions=classified,
        invoices=invoices,
        outstanding_invoices=outstanding,
        anomalies=anomalies,
        todos=list(notes.todos),
        sources=sources,
    )


# ── helpers ──────────────────────────────────────────────────────────────


def _describe_sources(
    visa: Path | None,
    invoices: Path | None,
    notes: Path | None,
    receipts: Path | None,
) -> Iterable[SourceFile]:
    if visa and visa.exists():
        yield _file_to_source(visa, "pdf")
    if invoices and invoices.exists():
        yield _file_to_source(invoices, "xlsx")
    if notes and notes.exists():
        yield _file_to_source(notes, "txt")
    if receipts and receipts.exists():
        for img in sorted(receipts.iterdir()):
            if img.is_file():
                yield _file_to_source(img, _image_kind(img))


def _file_to_source(
    path: Path, kind: Literal["pdf", "xlsx", "txt", "image", "unknown"]
) -> SourceFile:
    return SourceFile(
        path=path.name,
        kind=kind,
        bytes_size=path.stat().st_size,
    )


def _image_kind(path: Path) -> Literal["image", "unknown"]:
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}:
        return "image"
    return "unknown"
