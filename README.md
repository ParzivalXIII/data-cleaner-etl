# Financial Market Data Cleaner ETL

A production-grade ETL system for cleaning and validating financial market data (Forex, Crypto, Stocks). Built with FastAPI, SQLModel, and Pandas.

## Features

- **CSV Upload**: Upload market data CSV files for processing
- **Validation**: 8 built-in cleaning rules for market data quality
- **Async Processing**: Background ETL with status polling
- **Quality Reports**: Detailed cleaning reports with issue breakdowns
- **REST API**: Full REST API for dataset management and data access

## Quick Start

```bash
# Install dependencies
uv sync

# Run the server
uv run uvicorn app.main:app --reload

# Or with Docker
docker compose up --build
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Example Workflow

### 1. Create a Dataset

```bash
curl -X POST http://localhost:8000/api/v1/datasets \
  -H "Content-Type: application/json" \
  -d '{"name": "EUR/USD Historical", "asset_class": "forex", "symbol": "EURUSD"}'
```

### 2. Upload a CSV

```bash
curl -X POST http://localhost:8000/api/v1/datasets/1/runs \
  -F "file=@sample_forex.csv"
```

### 3. Poll for Results

```bash
curl http://localhost:8000/api/v1/runs/1
```

### 4. Get Quality Report

```bash
curl http://localhost:8000/api/v1/runs/1/report
```

### 5. Access Cleaned Data

```bash
curl http://localhost:8000/api/v1/runs/1/cleaned
```

## CSV Format

```csv
timestamp,symbol,asset_class,open,high,low,close,volume,bid,ask,spread,source,venue
2025-01-15T10:00:00Z,EURUSD,forex,1.0850,1.0855,1.0848,1.0852,,1.0852,1.0850,,OANDA,OANDA
2025-01-15T10:01:00Z,BTCUSD,crypto,43250.00,43300.00,43180.00,43250.00,1250.50,,,,,Coinbase
2025-01-15T10:00:00Z,AAPL,stock,185.50,186.00,185.20,185.75,5000000,,,185.75,YAHOO,NASDAQ
```

## Validation Rules

| Rule | Description | Applies To |
|------|-------------|------------|
| `broken_timestamp` | Invalid/missing timestamps | All |
| `out_of_order_timestamp` | Timestamps not in sequence | All |
| `impossible_price` | Zero/negative or absurd prices | All |
| `ohlc_consistency` | OHLC inconsistencies | All |
| `negative_volume` | Negative/zero volume | Crypto, Stock |
| `exact_duplicate` | Duplicate rows | All |
| `forex_spread` | Invalid forex spreads | Forex |
| `stock_session` | Outside US market hours | Stock |

## Project Structure

```
app/
├── api/           # FastAPI routes and schemas
├── core/          # Config, DB, exceptions, logging
├── models/        # SQLModel tables
├── repositories/ # Data access layer
├── services/      # Business logic
└── rules/         # Cleaning rules
```

## Development

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app

# Add a new dependency
uv add <package>
```

## Tech Stack

- **FastAPI**: Web framework
- **SQLModel**: ORM (SQLAlchemy + Pydantic)
- **Pandas**: Data processing
- **SQLite**: Database (can upgrade to PostgreSQL)
- **Structlog**: Structured logging

## License

MIT