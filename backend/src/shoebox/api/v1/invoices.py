"""GET /api/invoices — list of all invoices, with outstanding subset available."""

from fastapi import APIRouter, Query

from shoebox.deps import StateDep
from shoebox.domain.enums import InvoiceStatus
from shoebox.domain.models import Invoice

router = APIRouter()


@router.get(
    "/invoices",
    response_model=list[Invoice],
    summary="List every invoice",
)
def list_invoices(
    store: StateDep,
    only_outstanding: bool = Query(False, description="If true, return only unpaid invoices."),
) -> list[Invoice]:
    invoices = store.get().invoices
    if only_outstanding:
        return [i for i in invoices if i.status == InvoiceStatus.OUTSTANDING]
    return list(invoices)
