"""GET /api/sources — provenance metadata for every input file processed."""

from fastapi import APIRouter

from shoebox.deps import StateDep
from shoebox.domain.models import SourceFile

router = APIRouter()


@router.get(
    "/sources",
    response_model=list[SourceFile],
    summary="List the files that were parsed to build the current report",
)
def list_sources(store: StateDep) -> list[SourceFile]:
    return list(store.get().sources)
