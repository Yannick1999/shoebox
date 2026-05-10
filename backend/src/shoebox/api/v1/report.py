"""GET /api/report — return the consolidated Report."""

from fastapi import APIRouter

from shoebox.deps import StateDep
from shoebox.domain.models import Report

router = APIRouter()


@router.get(
    "/report",
    response_model=Report,
    summary="Get the current consolidated report",
    responses={409: {"description": "No report has been built yet."}},
)
def get_report(store: StateDep) -> Report:
    return store.get()
