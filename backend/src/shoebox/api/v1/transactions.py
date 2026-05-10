"""GET /api/transactions, GET /{id}, PATCH /{id} — list and override classification."""

from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from shoebox.deps import StateDep
from shoebox.domain.enums import Category
from shoebox.domain.models import Transaction
from shoebox.errors import TransactionNotFound

router = APIRouter()


class TransactionPatch(BaseModel):
    """Payload for PATCH /transactions/{id}.

    Only the classification can be overridden via the API. Other fields are
    derived from the source documents and must stay immutable.

    When `user_overridden` is omitted or `true`, the change is recorded as a
    manual override (shows up in the UI's "Your overrides" section).
    Send `false` to undo a previous override — used by the UI's Undo button.
    """

    model_config = ConfigDict(extra="forbid")

    category: Category
    user_overridden: bool = True


@router.get(
    "/transactions",
    response_model=list[Transaction],
    summary="List every parsed transaction (Visa + receipts)",
)
def list_transactions(store: StateDep) -> list[Transaction]:
    return list(store.get().transactions)


@router.get(
    "/transactions/{txn_id}",
    response_model=Transaction,
    summary="Fetch a single transaction by id",
    responses={404: {"description": "Unknown transaction id."}},
)
def get_transaction(txn_id: str, store: StateDep) -> Transaction:
    txn = store.get().transaction_by_id(txn_id)
    if txn is None:
        raise TransactionNotFound(detail=f"transaction {txn_id} not found")
    return txn


@router.patch(
    "/transactions/{txn_id}",
    response_model=Transaction,
    summary="Override the classification of a transaction (e.g. mark a personal charge as business)",
    responses={
        404: {"description": "Unknown transaction id."},
        409: {"description": "No report has been built yet."},
    },
)
def patch_transaction(
    txn_id: str,
    patch: TransactionPatch,
    store: StateDep,
) -> Transaction:
    return store.patch_transaction(
        txn_id,
        category=patch.category,
        user_overridden=patch.user_overridden,
        today=date.today(),
    )
