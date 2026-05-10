"""Health endpoint — also reports whether a Report is currently held in memory."""

from fastapi import APIRouter

from shoebox import __version__
from shoebox.deps import StateDep

router = APIRouter()


@router.get("/health", summary="Liveness + state probe")
def health(store: StateDep) -> dict[str, object]:
    return {
        "status": "ok",
        "version": __version__,
        "has_report": store.has_report,
    }
