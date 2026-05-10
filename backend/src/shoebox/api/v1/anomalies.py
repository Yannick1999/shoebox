"""GET /api/anomalies — duplicates, refunds, personal charges, OCR issues, etc."""

from fastapi import APIRouter, Query

from shoebox.deps import StateDep
from shoebox.domain.enums import AnomalyKind
from shoebox.domain.models import Anomaly

router = APIRouter()


@router.get(
    "/anomalies",
    response_model=list[Anomaly],
    summary="List detected anomalies (duplicates, personal charges, refunds, etc.)",
)
def list_anomalies(
    store: StateDep,
    kind: AnomalyKind | None = Query(None, description="Filter by anomaly kind."),
) -> list[Anomaly]:
    anomalies = store.get().anomalies
    if kind is not None:
        return [a for a in anomalies if a.kind == kind]
    return list(anomalies)
