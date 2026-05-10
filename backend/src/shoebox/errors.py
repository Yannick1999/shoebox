"""Application exception hierarchy + JSON error handler.

Errors serialize as RFC 7807 'application/problem+json' so clients can branch
on a stable `type` URI rather than parsing English strings.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ShoeboxError(Exception):
    """Base for application-defined errors."""

    status_code: int = 500
    type_uri: str = "about:blank"
    title: str = "Internal error"

    def __init__(self, detail: str | None = None, **extras: object) -> None:
        super().__init__(detail or self.title)
        self.detail = detail or self.title
        self.extras = extras


class NoReportYet(ShoeboxError):
    status_code = 409
    type_uri = "https://shoebox.local/errors/no-report"
    title = "No report has been built yet"


class TransactionNotFound(ShoeboxError):
    status_code = 404
    type_uri = "https://shoebox.local/errors/transaction-not-found"
    title = "Transaction not found"


class InvoiceNotFound(ShoeboxError):
    status_code = 404
    type_uri = "https://shoebox.local/errors/invoice-not-found"
    title = "Invoice not found"


class IngestionError(ShoeboxError):
    status_code = 422
    type_uri = "https://shoebox.local/errors/ingestion"
    title = "Could not ingest the provided sources"


def _problem(request: Request, exc: ShoeboxError) -> JSONResponse:
    body = {
        "type": exc.type_uri,
        "title": exc.title,
        "status": exc.status_code,
        "detail": exc.detail,
        "instance": str(request.url),
        **exc.extras,
    }
    return JSONResponse(
        status_code=exc.status_code,
        content=body,
        media_type="application/problem+json",
    )


def _validation_problem(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        media_type="application/problem+json",
        content={
            "type": "https://shoebox.local/errors/validation",
            "title": "Request validation failed",
            "status": 422,
            "errors": exc.errors(),
            "instance": str(request.url),
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ShoeboxError, _problem)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_problem)  # type: ignore[arg-type]
