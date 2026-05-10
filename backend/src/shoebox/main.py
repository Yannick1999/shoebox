"""FastAPI app factory + lifespan + middleware."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shoebox import __version__
from shoebox.api.router import api_router
from shoebox.errors import register_exception_handlers
from shoebox.services.state_store import StateStore
from shoebox.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = StateStore()
    yield
    app.state.store = None


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Shoebox API",
        description=(
            "Backend for the RPG Dev Challenge Spring 2026 — turn a freelancer's "
            "quarterly mess into an actionable overview."
        ),
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url=None,
        openapi_tags=[
            {"name": "process", "description": "Upload a shoebox or load demo data."},
            {"name": "report", "description": "The consolidated overview."},
            {"name": "transactions", "description": "Individual financial transactions, with classification override."},
            {"name": "invoices", "description": "Outgoing invoices."},
            {"name": "anomalies", "description": "Detected issues to fix."},
            {"name": "sources", "description": "Provenance: which files were parsed."},
            {"name": "state", "description": "Reset and health."},
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api")
    return app


app = create_app()
