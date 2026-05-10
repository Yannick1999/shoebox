"""End-to-end API tests via httpx.AsyncClient.

These exercise the full HTTP stack: dependency injection, request validation,
and the StateStore mutations. They don't exercise the parsers (the demo data
load goes through them once, but the focus is on API behaviour).
"""

import pytest
from httpx import ASGITransport, AsyncClient

from shoebox.main import create_app
from shoebox.services.state_store import StateStore


@pytest.fixture
def app():
    app = create_app()
    # Replace lifespan-allocated store with a fresh one for hermetic tests.
    app.state.store = StateStore()
    return app


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://t") as ac:
        yield ac


# ── basic ────────────────────────────────────────────────────────────────


async def test_health_returns_ok_before_any_processing(client) -> None:
    r = await client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["has_report"] is False


async def test_report_409_before_processing(client) -> None:
    r = await client.get("/api/report")
    assert r.status_code == 409
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["type"] == "https://shoebox.local/errors/no-report"


# ── demo flow ────────────────────────────────────────────────────────────


async def test_process_demo_then_report(client) -> None:
    r = await client.post("/api/process?demo=true")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["period"] == "Q1 2025"
    assert body["bottom_line"]["revenue_paid"] == "14250.00"
    assert body["bottom_line"]["revenue_outstanding"] == "3250.00"

    r = await client.get("/api/report")
    assert r.status_code == 200
    assert r.json()["bottom_line"]["net_profit"] == "13240.38"


async def test_health_reports_has_report_after_processing(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/health")
    assert r.json()["has_report"] is True


async def test_transactions_endpoint(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/transactions")
    assert r.status_code == 200
    txns = r.json()
    assert len(txns) == 39  # 36 Visa + 3 receipts


async def test_invoices_endpoint(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/invoices")
    assert len(r.json()) == 9
    r = await client.get("/api/invoices?only_outstanding=true")
    assert len(r.json()) == 2


async def test_anomalies_endpoint_filtering(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/anomalies")
    assert r.status_code == 200
    all_anoms = r.json()
    assert len(all_anoms) >= 10

    r = await client.get("/api/anomalies?kind=duplicate_charge")
    assert all(a["kind"] == "duplicate_charge" for a in r.json())
    assert len(r.json()) == 3  # Adobe Jan6, Shopify Feb15, VRBO Mar10


async def test_sources_endpoint(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/sources")
    sources = r.json()
    # Visa + xlsx + notes + 5 receipt files = 8
    assert len(sources) == 8
    kinds = {s["kind"] for s in sources}
    assert {"pdf", "xlsx", "txt", "image"}.issubset(kinds)


# ── override flow ────────────────────────────────────────────────────────


async def test_patch_transaction_changes_classification_and_recomputes(client) -> None:
    """The Petco charge starts personal; the user re-classifies it as business.

    After the PATCH, the bottom line should reflect the change AND the personal
    anomaly for Petco should disappear.
    """
    await client.post("/api/process?demo=true")
    r = await client.get("/api/transactions")
    petco = next(t for t in r.json() if "PETCO" in t["merchant"])
    assert petco["category"] == "personal"
    assert petco["user_overridden"] is False

    before = await client.get("/api/report")
    before_personal = before.json()["bottom_line"]["expenses_personal_on_card"]

    r = await client.patch(
        f"/api/transactions/{petco['id']}",
        json={"category": "business_expense"},
    )
    assert r.status_code == 200
    updated = r.json()
    assert updated["category"] == "business_expense"
    assert updated["user_overridden"] is True

    after = await client.get("/api/report")
    after_personal = after.json()["bottom_line"]["expenses_personal_on_card"]
    # Petco was $47.83 personal; moving it to business removes it from personal total.
    assert float(before_personal) - float(after_personal) == pytest.approx(47.83)

    # The personal-on-business-card anomaly count should drop by exactly 1.
    anoms = await client.get("/api/anomalies?kind=personal_on_business_card")
    petco_anoms = [a for a in anoms.json() if any(petco["id"] in r for r in a["references"])]
    assert petco_anoms == []


async def test_patch_unknown_transaction_returns_404(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.patch(
        "/api/transactions/txn_doesnotexist",
        json={"category": "business_expense"},
    )
    assert r.status_code == 404


async def test_patch_invalid_category_returns_422(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.get("/api/transactions")
    txn = r.json()[0]
    r = await client.patch(
        f"/api/transactions/{txn['id']}",
        json={"category": "not_a_real_category"},
    )
    assert r.status_code == 422


# ── reset flow ───────────────────────────────────────────────────────────


async def test_delete_state_resets(client) -> None:
    await client.post("/api/process?demo=true")
    r = await client.delete("/api/state")
    assert r.status_code == 204

    r = await client.get("/api/health")
    assert r.json()["has_report"] is False

    r = await client.get("/api/report")
    assert r.status_code == 409
