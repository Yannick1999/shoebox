"""DELETE /api/state — clear the in-memory report."""

from fastapi import APIRouter, status

from shoebox.deps import StateDep

router = APIRouter()


@router.delete(
    "/state",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reset: clear the in-memory report so a new one can be uploaded",
)
def reset_state(store: StateDep) -> None:
    store.clear()
