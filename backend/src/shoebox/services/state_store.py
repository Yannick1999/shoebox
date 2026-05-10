"""In-memory state store. Single-user, single-process, lost on restart.

Promotion to SQLite would be a one-file change: this class is the only thing
that holds mutable state in the whole backend.
"""

from __future__ import annotations

from datetime import date
from threading import RLock

from shoebox.domain.enums import AnomalyKind, Category, Confidence
from shoebox.domain.models import Report, Transaction
from shoebox.errors import NoReportYet, TransactionNotFound
from shoebox.pipeline.detect import detect_personal_charges
from shoebox.pipeline.report import compute_bottom_line


class StateStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._report: Report | None = None

    @property
    def has_report(self) -> bool:
        with self._lock:
            return self._report is not None

    def replace(self, report: Report) -> None:
        with self._lock:
            self._report = report

    def clear(self) -> None:
        with self._lock:
            self._report = None

    def get(self) -> Report:
        with self._lock:
            if self._report is None:
                raise NoReportYet()
            return self._report

    def patch_transaction(
        self,
        txn_id: str,
        *,
        category: Category,
        today: date,
        user_overridden: bool = True,
    ) -> Transaction:
        """Override the classification of a single transaction, or undo a prior override.

        - When `user_overridden=True` (default) the transaction is marked as
          manually re-classified and shows up in the Overrides section.
        - When `user_overridden=False` the override is cleared (used by the
          UI's "undo" button). The classifier won't second-guess the value
          but the transaction also stops appearing in Overrides.

        Re-derives the bottom line and the personal-charge anomalies; leaves
        duplicate / refund / outstanding-invoice / receipt-OCR anomalies alone
        since they don't depend on category.
        """
        with self._lock:
            report = self.get()
            old = report.transaction_by_id(txn_id)
            if old is None:
                raise TransactionNotFound(detail=f"transaction {txn_id} not found")

            if user_overridden:
                update = {
                    "category": category,
                    "user_overridden": True,
                    "classification_confidence": Confidence.HIGH,
                    "classification_reasons": (
                        f"user override (was {old.category.value})",
                    ),
                }
            else:
                update = {
                    "category": category,
                    "user_overridden": False,
                    "classification_reasons": (
                        "reset to original classification by user",
                    ),
                }
            new_txn = old.model_copy(update=update)

            new_txns = tuple(
                new_txn if t.id == txn_id else t for t in report.transactions
            )
            new_txns = tuple(sorted(new_txns, key=lambda t: (t.date, t.id)))

            kept_anomalies = tuple(
                a
                for a in report.anomalies
                if a.kind != AnomalyKind.PERSONAL_ON_BUSINESS_CARD
            )
            new_personal = tuple(detect_personal_charges(new_txns))
            new_anomalies = tuple(
                sorted(kept_anomalies + new_personal, key=lambda a: a.id)
            )
            new_bottom_line = compute_bottom_line(new_txns, report.invoices)

            self._report = report.model_copy(
                update={
                    "transactions": new_txns,
                    "anomalies": new_anomalies,
                    "bottom_line": new_bottom_line,
                }
            )
            return new_txn

        # `today` is currently unused — the personal-charge detector doesn't
        # need it. We accept it in the signature so future cross-anomaly
        # invariants (e.g. recomputing outstanding invoices) can plug in
        # without changing callers.
        _ = today
