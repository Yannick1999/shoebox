"""Shared fixtures."""

from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def demo_dir() -> Path:
    """The bundled Q1 2025 shoebox shipped with the challenge."""
    here = Path(__file__).resolve().parent
    # tests/ -> backend/ -> shoebox/ -> data/demo/
    return here.parent.parent / "data" / "demo"


@pytest.fixture(scope="session")
def visa_pdf(demo_dir: Path) -> Path:
    return demo_dir / "Visa_Statement_Q12025.pdf"


@pytest.fixture(scope="session")
def invoices_xlsx(demo_dir: Path) -> Path:
    return demo_dir / "invoices.xlsx"


@pytest.fixture(scope="session")
def notes_txt(demo_dir: Path) -> Path:
    return demo_dir / "notes.txt"


@pytest.fixture(scope="session")
def receipts_dir(demo_dir: Path) -> Path:
    return demo_dir / "receipts"
