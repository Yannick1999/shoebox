"""End-to-end golden snapshot test of the pipeline against the bundled shoebox.

This single test exercises every parser, the classifier, every detector,
the reconciler, and the report builder. If any of them regress, this test
will fail with a clear diff against tests/snapshots/__snapshots__/.

To regenerate the snapshot after an intentional change:
    uv run pytest tests/integration/test_pipeline_golden.py --snapshot-update
"""

from datetime import UTC, date, datetime
from pathlib import Path

from shoebox.pipeline.run import build_report

# Fixed, deterministic clock so the snapshot is reproducible across machines.
_FIXED_TODAY = date(2025, 5, 10)
_FIXED_GENERATED_AT = datetime(2025, 5, 10, 12, 0, 0, tzinfo=UTC)


def test_full_pipeline_matches_snapshot(demo_dir: Path, snapshot) -> None:
    report = build_report(
        visa_pdf=demo_dir / "Visa_Statement_Q12025.pdf",
        invoices_xlsx=demo_dir / "invoices.xlsx",
        notes_txt=demo_dir / "notes.txt",
        receipts_dir=demo_dir / "receipts",
        today=_FIXED_TODAY,
        generated_at=_FIXED_GENERATED_AT,
        period="Q1 2025",
    )
    assert report.model_dump(mode="json") == snapshot


def test_full_pipeline_is_deterministic(demo_dir: Path) -> None:
    """Same inputs -> identical Report bytes."""
    a = build_report(
        visa_pdf=demo_dir / "Visa_Statement_Q12025.pdf",
        invoices_xlsx=demo_dir / "invoices.xlsx",
        notes_txt=demo_dir / "notes.txt",
        receipts_dir=demo_dir / "receipts",
        today=_FIXED_TODAY,
        generated_at=_FIXED_GENERATED_AT,
    )
    b = build_report(
        visa_pdf=demo_dir / "Visa_Statement_Q12025.pdf",
        invoices_xlsx=demo_dir / "invoices.xlsx",
        notes_txt=demo_dir / "notes.txt",
        receipts_dir=demo_dir / "receipts",
        today=_FIXED_TODAY,
        generated_at=_FIXED_GENERATED_AT,
    )
    assert a.model_dump_json() == b.model_dump_json()
