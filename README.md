# Shoebox

> Turn a freelancer's quarterly mess of PDFs, spreadsheets, notes and receipts into a single actionable overview — *what you made, what you spent, what's wrong, and what to do next.*

Built for the **RPG Dev Challenge — Spring 2026**.

---

## What it does

Point the tool at a folder containing:

- a business credit card statement (PDF)
- an invoices spreadsheet (xlsx)
- a free-form notes file (txt)
- receipts (PNG / JPEG, possibly handwritten, possibly not even receipts)

…and it produces a single dashboard with:

- **Bottom line** — revenue, expenses, net profit
- **Money you're owed** — outstanding invoices with days-late
- **Stuff to fix** — personal charges on the business card, duplicate billings, refunds, non-receipt files, hard-to-read receipts
- **Todos** — actionable items lifted from the freelancer's own notes

You can re-classify any transaction with one click; the bottom line and anomaly list update live.

UI is bilingual (English + Canadian French) with auto-detection from the browser language.

---

## Why I built it this way

The brief is deliberately open. The judgment calls I made:

- **One pipeline, four sources, one dashboard** — not a generic ETL framework, not a multi-page admin panel. Every artifact serves the freelancer's Monday-morning question: *what do I need to do this week to close my quarter?*
- **Detect, don't decide for them.** The tool flags Petco as personal because the freelancer's own notes say so, but every classification is overridable in one click and tells the user *why*. A black-box accountant-in-a-box would be worse than no tool at all.
- **100% local, no paid APIs** — both because the brief asks for it and because freelance financial data carries real privacy implications worth being deliberate about (a production version with a vision LLM would warrant explicit consent, contractual data handling, and probably content-hashed caching to bound exposure).
- **Determinism over cleverness.** Same shoebox in → same Report JSON out, byte-for-byte. One golden snapshot test (`test_pipeline_golden.py`) covers every parser, classifier rule and detector at once.

What I deliberately didn't build, and why, is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#whats-deliberately-not-built).

---

## Quick start

### Prerequisites

```bash
brew install python@3.12 node uv tesseract tesseract-lang
```

(or your distro's equivalent — Tesseract needs both `eng` and `fra` language data).

### Run

```bash
make install   # uv sync + npm install
make dev       # backend on :8000, frontend on :5173
```

Open <http://localhost:5173> and click **Use demo data (Q1 2025)**.

The demo runs against the bundled `data/demo/` shoebox in ~30 seconds (most of which is OCR'ing the 5 receipt images). After that, every interaction is instant.

### Other commands

```bash
make test           # 134 tests total (backend + frontend)
make test-backend   # 117 pytest tests, ~3 min (Tesseract OCR is the slow part)
make test-frontend  # 17 Vitest tests, ~1.5 s
make lint           # ruff check
make format         # ruff format + autofix
make build          # production frontend build
```

The OpenAPI / Swagger docs live at <http://localhost:8000/docs> when the backend is running.

---

## Project layout

```
shoebox/
├── backend/              ← FastAPI + Pydantic pipeline
├── frontend/             ← React + Vite + Tailwind
├── data/demo/            ← bundled Q1 2025 shoebox
├── docs/ARCHITECTURE.md  ← design rationale, patterns, what's NOT built
└── Makefile
```

---

## What's bundled in the demo data

The freelancer is a Montreal-based pigiste named Claude E. Shannon. Their Q1 2025 includes:

| Source | Contains | Pieces of mess to detect |
|---|---|---|
| `Visa_Statement_Q12025.pdf` | 36 transactions Jan–Mar | 3 real bank double-billings (Adobe Jan 6, Shopify Feb 15, VRBO Mar 10), 2 refunds with unicode en-dash, Petco charge by accident, 3 Netflix subscriptions, U+2013 minus signs everywhere |
| `invoices.xlsx` | 9 invoices, 7 paid + 2 outstanding | 5 different date formats in the same column (`1/5/2025`, `Jan 18, 25`, `February 15, 2025`, `Mar 28 - 2025`, `3/18/25`) |
| `notes.txt` | freeform todos + classification hints | "petco was for baxter (the dog)", "netflix is on this card by accident — move to personal" |
| `receipts/` (5 images) | 3 valid receipts + 2 traps | `chat_gpt.jpg` is a photo of a dachshund, not a receipt; `artsupplies.jpeg` is handwritten and Tesseract can't read it |

Tool runs end-to-end against this dataset and surfaces every piece of mess.

---

## Stack

- **Backend**: Python 3.12, FastAPI, Pydantic v2, pdfplumber, openpyxl, pytesseract, Pillow, python-dateutil, uv
- **Frontend**: React 19, Vite 8, Tailwind CSS v4, plain JavaScript (per the stack listed in the brief), custom i18n (~80 strings)
- **Testing**: pytest + pytest-asyncio + httpx + syrupy (117 backend tests, including the golden snapshot of the full pipeline) and Vitest + Testing Library (17 frontend component / i18n tests) — 134 in total
- **Tooling**: ruff (lint + format), Makefile

---

## If I had another month + paid APIs

Where I would take this, in rough order of impact:

### 1. Replace the OCR + parsing layer with a vision LLM
**Today**: Tesseract + 8 mitigation layers (preprocessing, multi-PSM cascade, candidate scoring, sanity checks, ambiguity flagging) for ~500 LOC. Handles 4 of 5 demo receipts and correctly flags the 5th. Misses the handwritten Chen's Art Supply receipt.

**With a vision LLM** (Claude Sonnet 4.6, GPT-4o, or local Llama 3.2 Vision via Ollama for the open-source path): point it at any image / PDF and ask for structured JSON. ~6 hours of code disappears, the handwritten receipt gets parsed correctly, and the same code path handles arbitrary new sources (other languages, other receipt formats, scanned PDFs).

**What stays**: every domain model, the classifier, every detector, the reconciler, the report builder. **The business logic is 60% of the value and is LLM-independent.**

**Trade-off**: I'd add a content-hashed cache of LLM responses so the determinism guarantee survives.

### 2. Persist user overrides
**Today**: in-memory state, lost on backend restart. The freelancer can re-classify Petco as business, but if they restart the server they have to redo it.

**With a month**: SQLite + SQLModel + an event-log of override operations. A re-import of the shoebox replays the user's corrections automatically. ~1 day.

### 3. Replace rule-based classification with a learned model
**Today**: ~30 hand-coded vendor rules + the freelancer's notes as oracle. Covers their use case, won't generalize to a new freelancer's vendors.

**With a month**: tiny scikit-learn classifier trained on the user's accumulated overrides. Each PATCH becomes a labeled example. After a month of use, the classifier knows their categories better than any rule list.

### 4. Smarter upload UI
**Today**: click-to-pick or drag-and-drop multi-file upload, with extension filtering, a stepped processing overlay during the ~30 s OCR pass, and a "Use demo data" shortcut. Either path goes through the same `POST /api/process` endpoint.

**With a month**: real-time progress (Server-Sent Events streaming the per-file parser status instead of fake-stepped timers), file-type validation surfaced inline, batch preview before processing, ability to add receipts incrementally to an existing report rather than rebuilding from scratch.

### 5. PDF export of the report
For sending to the freelancer's accountant. Pure HTML-to-PDF via WeasyPrint, half a day.

### 6. Multi-currency support
With a daily FX snapshot stored at ingest time, so historical reports stay reproducible regardless of when you generate them.

### 7. The full observability story
OpenTelemetry traces through `opentelemetry-instrumentation-fastapi`, structured logs (`structlog` + correlation IDs), Sentry. Half a day.

---

## What I'd ask Sadegh on day 2

If I had access to a stakeholder, the questions would be:

1. **Real volume**: are we sizing for one freelancer's quarter (≈40 transactions, 5 receipts) or for a small accounting firm processing 30 freelancers a quarter? Affects everything from the pipeline architecture (sync vs async) to the OCR strategy (Tesseract vs vision LLM tradeoff).
2. **Classification ground truth**: would the freelancer rather see *all* anomalies and dismiss the false positives, or only see *high-confidence* ones and risk missing real issues? I picked the former (recall over precision) but it's a product call.
3. **Regulated vs. assistive**: is the report ever shown to the tax authority directly, or always passed through the freelancer's accountant? If the former, the classifier needs auditing and explainability that the demo has but doesn't yet formally guarantee.

I shipped without asking these because guessing reasonably and documenting the assumption is faster than blocking on a Slack reply. But these are the conversations I'd open on day 1 of real product work.

---

## License

MIT — bundle, modify, ship.

---

Built in Python, with Claude Code as a coding assistant. Architectural decisions, scoping calls, and trap detection in the demo data are mine — see `docs/ARCHITECTURE.md` for the rationale. Submitted as part of the RPG Dev Challenge.
