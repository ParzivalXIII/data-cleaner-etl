"""CleanedRecord SQLModel table definition - cleaned and validated market data."""

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class CleanedRecord(SQLModel, table=True):
    """Cleaned market data records after ETL processing."""

    __tablename__ = "cleaned_records"

    # Primary key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Foreign key to Run
    run_id: int = Field(foreign_key="runs.id", index=True, description="Parent run")

    # Row index (matches RawRecord for traceability)
    row_index: int = Field(description="Original row index in CSV")

    # Core fields (same as RawRecord but cleaned)
    timestamp: datetime = Field(description="Normalized timestamp (UTC)")
    symbol: str = Field(index=True, description="Normalized symbol")
    asset_class: str = Field(description="forex | crypto | stock")

    # OHLCV (validated and normalized)
    open: Optional[float] = Field(default=None)
    high: Optional[float] = Field(default=None)
    low: Optional[float] = Field(default=None)
    close: Optional[float] = Field(default=None)
    volume: Optional[float] = Field(default=None)

    # Forex-specific
    bid: Optional[float] = Field(default=None)
    ask: Optional[float] = Field(default=None)
    spread: Optional[float] = Field(default=None)

    # Stock-specific
    adjusted_close: Optional[float] = Field(default=None)

    # Metadata
    source: Optional[str] = Field(default=None)
    venue: Optional[str] = Field(default=None)

    # Cleaning action tracking
    cleaning_action: str = Field(
        description="kept | corrected | imputed | dropped"
    )
    cleaning_reason: Optional[str] = Field(
        default=None, description="e.g., 'duplicate removed', 'impossible price corrected'"
    )

    # Created timestamp
    created_at: datetime = Field(default_factory=datetime.utcnow)