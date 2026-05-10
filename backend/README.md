# Backend

FastAPI service that ingests a freelancer's shoebox folder and produces a structured `Report`.

## Run

```bash
uv sync
uv run uvicorn shoebox.main:app --reload --port 8000
```

OpenAPI docs at http://localhost:8000/docs.

## Test

```bash
uv run pytest
```

## Lint

```bash
uv run ruff check src tests --fix
uv run ruff format src tests
```
