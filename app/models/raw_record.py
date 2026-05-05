"""RawRecord SQLModel table definition - staging table for raw CSV data."""

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class RawRecord(SQLModel, table=True):
    """Raw market data records from CSV upload - before cleaning."""

    __tablename__ = "raw_records"

    # Primary key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Foreign key to Run
    run_id: int = Field(foreign_key="runs.id", index=True, description="Parent run")

    # Row index for traceability
    row_index: int = Field(description="Original row index in CSV")

    # Core fields (mirroring the CSV schema)
    timestamp: str = Field(description="Raw timestamp string from CSV")
    symbol: str = Field(index=True, description="Symbol from CSV")
    asset_class: str = Field(description="forex | crypto | stock")

    # OHLCV (optional for forex)
    open: Optional[float] = Field(default=None)
    high: Optional[float] = Field(default=None)
    low: Optional[float] = Field(default=None)
    close: Optional[float] = Field(default=None)
    volume: Optional[float] = Field(default=None)

    # Forex-specific (optional)
    bid: Optional[float] = Field(default=None)
    ask: Optional[float] = Field(default=None)
    spread: Optional[float] = Field(default=None)

    # Stock-specific (optional)
    adjusted_close: Optional[float] = Field(default=None)

    # Metadata
    source: Optional[str] = Field(default=None)
    venue: Optional[str] = Field(default=None)

    # Created timestamp
    created_at: datetime = Field(default_factory=datetime.utcnow)