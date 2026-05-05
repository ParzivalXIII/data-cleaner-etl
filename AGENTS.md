# AGENTS.md — Financial Market Data Cleaner ETL

## Quick start

```bash
uv sync                        # install all deps (incl. dev)
uv add <pkg>                   # add a runtime dependency
uv add --dev <pkg>             # add a dev dependency
pytest                          # run tests
uv run python -m app.main      # start the app (once wired)
```

**No linter, formatter, or type checker is installed.** No pre-commit, no CI. This is a greenfield project — only `pyproject.toml`, `main.py`, `uv.lock`, and `.gitignore` exist.

## Architecture

Expected structure (not yet created — follow this when implementing):

```
app/
├── api/            # route handlers (thin), dependencies
├── core/           # config, database, exceptions, logging
├── models/         # SQLModel table models + Pydantic schemas
├── repositories/   # data access layer (SQLModel/SQLAlchemy)
├── services/       # business logic
└── main.py         # FastAPI app creation, lifespan, exception handlers
```

- `app/main.py` is the entrypoint, **not** `main.py` (which is a leftover stub).
- Service-oriented: route handlers delegate to service classes, which use repositories.
- Dependency injection via FastAPI `Depends()` for DB sessions, auth, etc.
- Custom exception hierarchy: `AppError` base → `ValidationError`, `NotFoundError`, `BusinessLogicError`, `DatabaseError`.
- Structured logging via `structlog` (JSON output). Correlation IDs on requests.

## Tech stack notes

| Tool | Version / Notes |
|---|---|
| Python | 3.12 only (`.python-version`) |
| Package manager | `uv` (v0.10.2) |
| FastAPI | `fastapi[standard]` extras |
| ORM | SQLModel 0.0.38+ (SQLAlchemy + Pydantic) |
| DB driver | `aiosqlite` (async SQLite) |
| Data processing | `pandas >= 3.0.2` (copy-on-write default) |
| Config | `pydantic-settings` (env-based) |
| Testing | `pytest`, `pytest-asyncio`, `pytest-cov` |
| Server | `uvicorn[standard]` |

### Gotchas

- **`pandas >= 3.0.2`** — Copy-on-write is default. This is a very new pandas; avoid 2.x idioms.
- **`pytest-asyncio >= 1.3.0`** — This version range doesn't exist in reality. The constraint is a placeholder; actual resolved version may differ.
- **`fastapi[standard]`** already bundles `uvicorn[standard]` — the separate `uvicorn[standard]` dependency is redundant but harmless.
- **`pyproject.toml` lacks `[build-system]`** — Fine for an application, but `uv` may warn.

## Implementation conventions

- Type hints required on all function signatures.
- Pydantic v2 style: `model_validate()`, `model_dump()`, `@field_validator` (not `@validator`).
- SQLModel table models in `app/models/`; separate Pydantic request/response schemas in `app/api/schemas/`.
- Keep route handlers minimal — business logic lives in `app/services/`.
- Repository pattern for DB access: `app/repositories/` classes accept `Session`.
- Context managers for session/resource lifecycle.
- Precompile regex at module level (`re.compile`).
- `.env.example` should document all env vars.

## Market data domain

- **Forex**: 24/5 schedule (closed weekends).
- **Crypto**: 24/7 schedule.
- **Stocks**: exchange sessions + market holidays.
- Normalize timestamps to UTC. Handle symbol normalization across venues.
- Preserve raw input + cleaned output separately. Generate quality summaries.
- Validate: OHLCV, bid/ask/spread, adjusted close, source metadata.
- Detect: impossible prices, negative volume, duplicates, broken timestamps.
