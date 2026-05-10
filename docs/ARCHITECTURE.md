# Architecture

Stack: **Python 3.12 + FastAPI + Pydantic v2** (backend), **React + Vite + Tailwind v4** (frontend), **Tesseract** (OCR), **uv** (Python deps), **npm** (JS deps). 100% local execution — no external API calls at runtime.

## The five decisions that matter

1. **Functional core, imperative shell.** Parsers, classifier, detectors, reconciler, report builder are pure functions over Pydantic models. The only side-effectful layer is the FastAPI routes + the in-memory `StateStore`. Tests bypass HTTP and run on the pure pipeline directly.
2. **In-memory state, single seam.** All mutable state lives behind one `StateStore` class. Promotion to SQLite later is a one-file change.
3. **`Decimal` everywhere money lives.** Float is forbidden. A single `parse_money()` handles every messy format we observed (en-CA `$74.99`, fr-CA `40,80 $`, unicode en-dash refunds `–$40.00`, parentheses negatives, Excel floats).
4. **Content-addressed IDs.** `txn_id = sha256(date|amount|merchant|source|source_ref).hexdigest()[:16]`. Same input → same Report bytes. Unlocks the golden snapshot test that covers the whole pipeline in one assertion.
5. **No wall-clock time inside the pipeline.** `today` and `generated_at` are injected by the API layer. The pure `build_report()` is reproducible across machines and runs.

## Project layout

```
shoebox/
├── backend/                     ← Python + FastAPI
│   ├── pyproject.toml
│   ├── src/shoebox/
│   │   ├── domain/              ← pure Pydantic models, money, ids, enums
│   │   ├── pipeline/            ← parsers + classify + detect + reconcile + run
│   │   ├── ocr/                 ← Tesseract wrapper + preprocessing + extraction
│   │   ├── api/v1/              ← FastAPI routers (one file per resource)
│   │   ├── services/            ← StateStore + ingest
│   │   ├── deps.py              ← Annotated[T, Depends(...)] aliases
│   │   ├── errors.py            ← RFC 7807 problem+json
│   │   ├── settings.py          ← pydantic-settings, lru_cache
│   │   └── main.py              ← app factory + lifespan + middleware
│   └── tests/
│       ├── unit/                ← pure-function tests, parametrized
│       ├── integration/         ← parsers vs demo data + full HTTP via httpx
│       └── snapshots/           ← golden Report JSON
├── frontend/                    ← React + Vite + Tailwind
│   └── src/
│       ├── App.jsx
│       ├── api.js               ← thin fetch wrapper
│       ├── i18n.jsx             ← Context + dict (en/fr) + useFormatters()
│       ├── anomaly-render.js    ← client-side i18n templates for anomalies
│       └── components/          ← Header, Landing, Dashboard, BottomLine,
│                                  Outstanding, StuffToFix, Todos, LanguageToggle
├── data/demo/                   ← bundled Q1 2025 shoebox
├── docs/ARCHITECTURE.md         ← this file
├── Makefile                     ← make install / dev / test / lint / build
└── README.md
```

## The pipeline

```
shoebox/
   ↓
parsers (one per source type, each returns Pydantic models)
   visa_pdf.py ──┐
   invoices_xlsx.py ──┐
   notes_txt.py ─┐    │
   receipts_image.py ──┴── ocr/ (Tesseract cascade + scoring + sanity checks)
   ↓
classify (rule-based: notes hints > vendor blacklist > vendor whitelist > defaults)
   ↓
reconcile (skip cash receipts that overlap with Visa charges)
   ↓
detect (duplicates, refunds, personal-on-card, outstanding invoices)
   ↓
report builder (BottomLine + sorted collections + provenance)
```

Every stage is a pure function. The orchestration is `pipeline/run.py:build_report()`.

## Notable patterns

### Domain models (`backend/src/shoebox/domain/`)

```python
class DomainModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,                # immutability
        extra="forbid",             # surface schema drift
        str_strip_whitespace=True,
        validate_assignment=True,
    )
```

Every model in the codebase inherits from `DomainModel`. Mutations go through `model_copy(update=...)` — this is the only Pydantic v2 idiom that respects `frozen=True`.

### OCR cascade (`backend/src/shoebox/ocr/tesseract.py`)

Tesseract's PSM 6 (uniform block) is great on clean printed receipts but fails on the photographed parking receipt with wood-grain noise. We try multiple PSM/lang combos and keep the best:

```python
attempts = [
    ("fra+eng", 6),  # printed receipts (Bureau en Gros, Jean Coutu)
    ("fra+eng", 4),  # rescues parking.jpeg
    ("fra+eng", 11), # sparse fallback
    ("eng", 6),      # English-only fallback
]
```

Early-exit when PSM 6 hits ≥85% confidence, so the dev loop stays fast on the easy cases.

Extraction is candidate-with-scoring: every "TOTAL ... \$amount" pattern becomes a candidate, lines containing `sous-total / comptant / monnaie / TPS / TVQ` are penalized −60. The Jean Coutu receipt has \$12.99 sub-total + \$14.94 total + \$15.00 comptant + \$0.06 monnaie — the scorer correctly picks \$14.94.

### Classifier override hierarchy (`backend/src/shoebox/pipeline/classify.py`)

```
1. user_overridden=True  →  keep existing classification (highest priority)
2. amount < 0            →  REFUND
3. notes.txt hints       →  use the freelancer's own oracle (high confidence)
4. vendor blacklist      →  PETCO / NETFLIX / SPOTIFY = personal
5. vendor whitelist      →  ADOBE / CANVA / GOOGLE / SHOPIFY ... = business
6. cash receipts         →  default to business (per notes.txt)
7. fallback              →  UNCLASSIFIED with low confidence
```

Every classified transaction carries its own `classification_reasons` so the UI can show "why" on hover — auditable, no black box.

### Override flow (`backend/src/shoebox/services/state_store.py`)

`PATCH /api/transactions/{id}` lets the user override a classification. The store:
1. Updates the transaction with `user_overridden=True` and `classification_confidence=HIGH`.
2. Re-runs `detect_personal_charges` (the only detector that depends on category).
3. Recomputes `BottomLine`.
4. Keeps duplicate / refund / outstanding-invoice / receipt-OCR anomalies as-is — they don't depend on category.

Because the classifier respects `user_overridden`, the override survives any future re-runs of the pipeline.

### Frontend i18n

Custom Context + dictionary, no library. ~80 strings across `en` / `fr-CA`. The interesting bit: anomalies render their title/message/suggested-action **client-side** using `kind` + `references` + transaction lookups. The backend's English strings are kept as fallback for direct API consumers.

User-authored content (notes, invoice descriptions, merchant names) is never translated — only UI chrome is.

## Errors

`application/problem+json` per RFC 7807. Custom exceptions (`NoReportYet`, `TransactionNotFound`, `IngestionError`) carry their own `status_code` + `type_uri` + `title`. A single handler renders them.

## Testing

**Backend** — 117 tests, all green:

- **Unit** (`tests/unit/`): money parsing across 21 formats, ID determinism, classifier with each rule branch, detectors in isolation. Fast — runs in <0.1s.
- **Integration** (`tests/integration/`): each parser exercised against the bundled demo data; full HTTP via `httpx.AsyncClient` for every API endpoint.
- **Golden snapshot** (`tests/integration/test_pipeline_golden.py`): one assertion against the full Report JSON. If any parser, classifier rule, or detector regresses, this test catches it. Regenerate with `pytest --snapshot-update`.

**Frontend** — 17 tests via Vitest + Testing Library:
- Component tests for `BottomLine`, `StuffToFix`, `Overrides`
- i18n hook + helper tests (translation, persistence, language switch)

```
117 backend tests (~3 minutes, Tesseract OCR is the bottleneck)
 17 frontend tests (~1.5 seconds)
```

## What's deliberately not built

- **Database / persistence** — in-memory single-user is sufficient for the brief.
- **Auth** — single user, local.
- **Multi-currency** — every test data point is CAD.
- **Background jobs / Celery** — pipeline runs in <2s synchronously (excluding OCR).
- **Docker** — `uv sync && make dev` is the README's one-liner.
- **OpenTelemetry / Prometheus / Sentry** — log noise on a 48h project.
- **Property-based testing (hypothesis)** — golden snapshot covers the same risk in less time.
- **Ollama vision-LLM fallback for OCR** — `parse_receipts_dir(directory, *, fallback=...)` accepts an optional `(Path) -> ReceiptExtraction | None` callable that gets invoked when Tesseract is too unsure. We ship without wiring it (no Ollama dependency), but any backend can plug in by implementing one function — see "If I had a month" in the README.

## If I had a month + paid APIs

See README's final section. Headline: replace the OCR + parsing layer with a vision-capable LLM (Claude Sonnet, GPT-4o), keep all detectors / reconciler / report builder unchanged. The business logic is 60% of the value and stays language-model-independent.
