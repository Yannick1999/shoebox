"""Parser for the receipts/ folder.

Each image goes through the OCR cascade and the extraction layer; the result
is either:
  - a Transaction (Source.RECEIPT, payment_method.CASH) when we have a
    plausible total + date, or
  - an Anomaly when the file isn't a receipt or the extraction failed too
    badly to be useful.

We never silently drop a file: every image in receipts/ shows up somewhere in
the Report, so the freelancer always knows what we made of it.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from shoebox.domain.enums import (
    AnomalyKind,
    Confidence,
    PaymentMethod,
    Severity,
    Source,
)
from shoebox.domain.ids import anomaly_id, transaction_id
from shoebox.domain.models import Anomaly, ReceiptParseResult, Transaction
from shoebox.ocr.extract import ReceiptExtraction, extract
from shoebox.ocr.tesseract import ocr_cascade

_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".heic"}

# Below this OCR confidence we always require explicit financial markers
# (a recognized total) before considering the file a receipt.
_LOW_CONFIDENCE_FLOOR = 60.0

# A fallback callable receives an image path and returns either a fully-built
# `ReceiptExtraction` (e.g. from a vision LLM) or None to defer to the default
# Tesseract result. The hook is intentionally generic so any backend can plug
# in: Ollama, a paid Vision API, a manual lookup table, etc.
ReceiptFallback = Callable[[Path], ReceiptExtraction | None]


def parse_receipts_dir(
    directory: str | Path,
    *,
    fallback: ReceiptFallback | None = None,
) -> ReceiptParseResult:
    """Walk a folder of images and return Transactions + Anomalies.

    `fallback` is invoked only when the Tesseract pass is too unsure to extract
    a total or a date. Defaults to None — the tool ships standalone with no
    LLM dependency. To enable a vision-LLM rescue path, pass a callable that
    sends the image to your model and returns a `ReceiptExtraction` (or None
    to keep the Tesseract result).
    """
    directory = Path(directory)
    if not directory.exists():
        return ReceiptParseResult()

    transactions: list[Transaction] = []
    anomalies: list[Anomaly] = []

    for path in sorted(directory.iterdir()):
        if path.is_dir():
            continue
        if path.suffix.lower() not in _IMAGE_EXTENSIONS:
            continue

        ocr = ocr_cascade(path)
        extraction = extract(ocr.text)
        outcome = _classify_outcome(ocr.mean_confidence, extraction)

        if outcome != "receipt" and fallback is not None:
            rescued = fallback(path)
            if rescued is not None:
                extraction = rescued
                outcome = _classify_outcome(100.0, extraction)

        if outcome == "receipt":
            transactions.append(
                _build_transaction(
                    path=path,
                    extraction=extraction,
                    ocr_confidence=ocr.mean_confidence,
                )
            )
        else:
            anomalies.append(
                _build_anomaly(path=path, outcome=outcome, extraction=extraction)
            )

    return ReceiptParseResult(
        transactions=tuple(transactions),
        anomalies=tuple(anomalies),
    )


def _classify_outcome(
    ocr_confidence: float, extraction: ReceiptExtraction
) -> str:
    """Decide whether a parsed file is a receipt, a low-confidence one, or not a receipt."""
    has_total = extraction.total is not None
    has_date = extraction.date is not None

    if has_total and has_date:
        return "receipt"
    if has_total or has_date:
        # Partial extraction — only treat as a receipt if OCR confidence backs it up.
        if ocr_confidence >= _LOW_CONFIDENCE_FLOOR:
            return "receipt_partial"
        return "low_confidence"
    # No total, no date.
    if ocr_confidence < _LOW_CONFIDENCE_FLOOR:
        return "low_confidence"
    return "non_receipt"


def _build_transaction(
    *, path: Path, extraction: ReceiptExtraction, ocr_confidence: float
) -> Transaction:
    assert extraction.total is not None
    assert extraction.date is not None

    flags = list(extraction.flags)
    confidence = Confidence.HIGH if ocr_confidence >= 80 else Confidence.MEDIUM
    if ocr_confidence < _LOW_CONFIDENCE_FLOOR:
        confidence = Confidence.LOW
        flags.append("low_ocr_confidence")

    merchant = extraction.merchant or path.stem
    source_ref = f"receipts/{path.name}"

    return Transaction(
        id=transaction_id(
            extraction.date,
            extraction.total,
            merchant,
            Source.RECEIPT,
            source_ref=source_ref,
        ),
        date=extraction.date,
        amount=extraction.total,
        currency="CAD",
        merchant=merchant,
        description=f"Receipt: {path.name}",
        source=Source.RECEIPT,
        source_ref=source_ref,
        payment_method=PaymentMethod.CASH,
        classification_confidence=confidence,
        flags=tuple(flags),
    )


def _build_anomaly(*, path: Path, outcome: str, extraction: ReceiptExtraction) -> Anomaly:
    if outcome == "non_receipt":
        kind = AnomalyKind.NON_RECEIPT_FILE
        severity = Severity.WARNING
        title = f"{path.name} doesn't look like a receipt"
        message = (
            "OCR returned text but no total amount or date could be detected. "
            "The file may be a photo, screenshot, or non-receipt image."
        )
        suggested = f"Move {path.name} out of the receipts/ folder, or replace with the actual receipt."
    else:  # low_confidence or receipt_partial without enough markers
        kind = AnomalyKind.LOW_OCR_CONFIDENCE
        severity = Severity.INFO
        title = f"{path.name}: OCR was unsure"
        message = (
            "The image is a receipt, but OCR could not reliably extract the total "
            "and/or the date. You can review the image manually and enter the values yourself."
        )
        suggested = f"Open {path.name} in the UI to verify and fill in the missing fields."

    return Anomaly(
        id=anomaly_id(kind, str(path)),
        kind=kind,
        severity=severity,
        title=title,
        message=message,
        references=(str(path),),
        suggested_action=suggested,
    )
