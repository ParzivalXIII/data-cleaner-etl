# AGENTS.md — Financial Market Data Cleaner ETL

## Quick start

```bash
uv sync                        # install all deps (incl. dev)
uv add <pkg>                   # add a runtime dependency
uv add --dev <pkg>             # add a dev dependency
uv build                        # builds sdist + wheel via hatchling
pytest                          # run tests
uv run uvicorn app.main:app --reload  # start dev server
docker compose up --build       # full stack
```

**No linter, formatter, or type checker is installed.** No pre-commit, no CI.

## Architecture (implemented)

```
app/
├── api/
│   ├── deps.py              # DI: get_db_session, get_dataset_service
│   ├── schemas.py            # Pydantic v2 request/response models
│   └── routes/
│       ├── datasets.py       # POST/GET/DELETE /api/v1/datasets
│       ├── runs.py           # POST upload, GET status, POST retry
│       └── data.py           # GET raw/cleaned/dropped/report
├── core/
│   ├── config.py             # pydantic-settings BaseSettings
│   ├── database.py           # aiosqlite async engine, session factory
│   ├── exceptions.py         # AppError → ValidationError, NotFoundError, etc.
│   └── logging.py            # structlog JSON output
├── models/
│   ├── dataset.py            # Dataset table
│   ├── run.py                # Run table (pending→parsing→...→completed/failed)
│   ├── raw_record.py         # RawRecord staging table
│   ├── cleaned_record.py     # CleanedRecord with cleaning_action/reason
│   └── quality_report.py     # QualityReport (JSON summary + breakdown)
├── repositories/
│   ├── dataset_repo.py       # Dataset CRUD
│   ├── run_repo.py           # Run CRUD, status updates, bulk ops
│   └── record_repo.py        # RawRecord & CleanedRecord bulk insert/query
├── rules/
│   ├── base.py               # Issue, RuleEntry, IssueSeverity, domain constants
│   ├── timestamp.py          # broken_timestamps, out_of_order
│   ├── price.py              # impossible_prices, ohlc_consistency
│   ├── volume.py             # negative_volume
│   ├── duplicate.py          # exact_duplicates
│   ├── forex.py              # forex_spread
│   └── session.py            # stock_session (US market hours + holidays)
├── services/
│   ├── dataset_service.py    # Business logic for datasets/runs/upload
│   └── etl_pipeline.py       # Parse → Stage → Validate → Transform → Write → Report
└── main.py                   # FastAPI app(), lifespan, exception handlers, include_routers
```

- `app/main.py` is the entrypoint. Stub `main.py` at repo root is dead code.
- Route handlers are thin. Business logic lives in `services/`, DB access in `repositories/`.
- Dependency injection via `Depends(get_dataset_service)`.

## API endpoints

```
POST   /api/v1/datasets                       # Create dataset
GET    /api/v1/datasets                       # List datasets
GET    /api/v1/datasets/{id}                  # Get dataset + latest run
DELETE /api/v1/datasets/{id}                  # Delete dataset + all runs
POST   /api/v1/datasets/{id}/runs             # Upload CSV (multipart) → triggers async ETL
GET    /api/v1/runs/{id}                      # Poll run status + progress
POST   /api/v1/runs/{id}/retry                # Retry failed run
GET    /api/v1/runs/{id}/raw                  # Raw records (paginated)
GET    /api/v1/runs/{id}/cleaned              # Cleaned records (paginated)
GET    /api/v1/runs/{id}/dropped              # Dropped records (paginated)
GET    /api/v1/runs/{id}/report               # Quality report (JSON)
GET    /health                                # Liveness
GET    /health/ready                          # Readiness (DB check)
```

## ETL flow

```
POST upload → status=pending → parsing → validating → transforming → writing → completed
                                                                              → failed
```

- Runs via FastAPI `BackgroundTasks` (in-process). No queue/broker needed for demo volume.
- Quality report generated per run: counts per issue type + per-issue breakdown.
- Raw CSV saved to `data/uploads/dataset_{id}/run_{id}/input.csv`.

## 8 cleaning rules

| Rule | Asset classes | What it catches |
|---|---|---|
| `broken_timestamp` | All | Unparseable, year<1900, future >1d |
| `out_of_order_timestamp` | All | Non-monotonic within same symbol |
| `impossible_price` | All | ≤0 or exceeds domain max |
| `ohlc_consistency` | All | Low>High, Open/Close outside [Low,High] |
| `negative_volume` | Stock, Crypto | Negative or zero volume |
| `exact_duplicate` | All | Consecutive identical rows |
| `forex_spread` | Forex | Spread ≤0 or >100 pips |
| `stock_session` | Stock | Outside Mon-Fri 9:30-16:00 ET or US holiday |

Rules registered in `app/rules/__init__.py:RULES` — filtering by `asset_class` at runtime.

## Tech stack gotchas

- **pandas >= 3.0.2** — Copy-on-write is default. Avoid 2.x idioms.
- **pytest-asyncio >= 1.3.0** — This version range doesn't exist. Constraint is a placeholder; resolved version differs.
- **fastapi[standard] bundles uvicorn[standard]** — The separate `uvicorn[standard]` dep is redundant but harmless.
- **`[build-system]` uses hatchling** — Set in `pyproject.toml`. `uv build` produces clean wheels.
- **SQLite + aiosqlite** — Good for demo. For production swap connection string + use `asyncpg`.
- **No Sentry / APM** — App has `sentry-sdk` from `fastapi[standard]` extras but it's not configured.

## Testing

```bash
pytest                              # all tests
pytest -v                           # verbose
pytest tests/test_api/              # API integration tests
pytest tests/test_rules/            # rule unit tests (stubs — implement as rules grow)
pytest --cov=app --cov-report=term-missing
```

- Tests use in-memory SQLite (`sqlite+aiosqlite:///:memory:`).
- Fixtures in `tests/conftest.py`: `engine`, `session`, `client`, `temp_upload_dir`.
- Sample CSVs in `tests/fixtures/` (forex, crypto, stock — each pre-seeded with known-bad rows).

## Domain notes

- **Forex**: 24/5. Timestamps typically UTC. Bid/ask/spread validated. Mean-reverting spread checks.
- **Crypto**: 24/7. No session validation. Volume is normally present.
- **Stocks**: US exchange sessions (9:30-16:00 ET). Holiday calendar hardcoded for 2025. Adjusted_close preserved.
- Timestamps normalized to UTC on write. Input timezone defaults to UTC (configurable per run).
- Symbols uppercased and stripped during transformation.
