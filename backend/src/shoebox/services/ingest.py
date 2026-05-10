"""Adapt incoming files (uploaded or bundled demo) into a `build_report` call."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path

from fastapi import UploadFile

from shoebox.domain.models import Report
from shoebox.errors import IngestionError
from shoebox.pipeline.run import build_report
from shoebox.settings import Settings

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".heic"}

# When the bundled demo data is loaded, pin "today" to the end of Q1 + a 30-day
# collection grace period. Otherwise the wall clock makes Q1 2025 invoices
# look hundreds of days overdue, which is technically correct but useless for
# evaluating the tool. The freelancer is reading this report at quarter-close,
# not from the future.
_DEMO_AS_OF_DATE = date(2025, 4, 30)


def ingest_demo(settings: Settings, *, today: date | None = None) -> Report:
    """Run the pipeline against the bundled demo data."""
    base = (Path(__file__).resolve().parent.parent.parent.parent / settings.demo_data_dir).resolve()
    if not base.exists():
        raise IngestionError(detail=f"demo dir not found: {base}")

    return _run_pipeline(
        visa_pdf=_first_or_none(base.glob("Visa_Statement*.pdf")),
        invoices_xlsx=_first_or_none(base.glob("invoices*.xlsx")),
        notes_txt=_first_or_none(base.glob("notes*.txt")),
        receipts_dir=base / "receipts" if (base / "receipts").exists() else None,
        today=today or _DEMO_AS_OF_DATE,
    )


async def ingest_uploads(
    files: Iterable[UploadFile], *, today: date | None = None
) -> Report:
    """Save the multipart-uploaded files into a temp directory and process them."""
    temp_dir = Path(tempfile.mkdtemp(prefix="shoebox-upload-"))
    try:
        visa, invoices, notes, receipts_dir = await _persist_uploads(files, temp_dir)
        if not any([visa, invoices, notes, receipts_dir]):
            raise IngestionError(detail="no usable files found in upload")
        return _run_pipeline(
            visa_pdf=visa,
            invoices_xlsx=invoices,
            notes_txt=notes,
            receipts_dir=receipts_dir,
            today=today,
        )
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


# ── internals ────────────────────────────────────────────────────────────


async def _persist_uploads(
    files: Iterable[UploadFile], temp_dir: Path
) -> tuple[Path | None, Path | None, Path | None, Path | None]:
    visa_pdf: Path | None = None
    invoices_xlsx: Path | None = None
    notes_txt: Path | None = None
    receipts_dir: Path = temp_dir / "receipts"
    receipts_dir.mkdir(exist_ok=True)
    has_receipt = False

    for upload in files:
        if not upload.filename:
            continue
        name = Path(upload.filename).name
        suffix = Path(name).suffix.lower()
        contents = await upload.read()

        if suffix == ".pdf" and visa_pdf is None:
            visa_pdf = temp_dir / name
            visa_pdf.write_bytes(contents)
        elif suffix == ".xlsx" and invoices_xlsx is None:
            invoices_xlsx = temp_dir / name
            invoices_xlsx.write_bytes(contents)
        elif suffix == ".txt" and notes_txt is None:
            notes_txt = temp_dir / name
            notes_txt.write_bytes(contents)
        elif suffix in _IMAGE_EXTS:
            (receipts_dir / name).write_bytes(contents)
            has_receipt = True

    return (
        visa_pdf,
        invoices_xlsx,
        notes_txt,
        receipts_dir if has_receipt else None,
    )


def _first_or_none(it: Iterable[Path]) -> Path | None:
    for p in it:
        return p
    return None


def _run_pipeline(
    *,
    visa_pdf: Path | None,
    invoices_xlsx: Path | None,
    notes_txt: Path | None,
    receipts_dir: Path | None,
    today: date | None,
) -> Report:
    now = datetime.now(UTC)
    return build_report(
        visa_pdf=visa_pdf,
        invoices_xlsx=invoices_xlsx,
        notes_txt=notes_txt,
        receipts_dir=receipts_dir,
        today=today or now.date(),
        generated_at=now,
    )
