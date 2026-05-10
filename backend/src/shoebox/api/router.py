"""Top-level API router that mounts all v1 endpoints under /api."""

from fastapi import APIRouter

from shoebox.api.v1 import (
    anomalies,
    health,
    invoices,
    process,
    report,
    sources,
    state,
    transactions,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["state"])
api_router.include_router(process.router, tags=["process"])
api_router.include_router(report.router, tags=["report"])
api_router.include_router(transactions.router, tags=["transactions"])
api_router.include_router(invoices.router, tags=["invoices"])
api_router.include_router(anomalies.router, tags=["anomalies"])
api_router.include_router(sources.router, tags=["sources"])
api_router.include_router(state.router, tags=["state"])
