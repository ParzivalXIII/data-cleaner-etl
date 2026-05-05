"""Dataset SQLModel table definition."""

from datetime import datetime
from typing import Optional

from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.run import Run


class Dataset(SQLModel, table=True):
    """A dataset represents a collection of market data with a common symbol/asset class."""

    __tablename__ = "datasets"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, description="User-given label for the dataset")
    asset_class: str = Field(description="forex | crypto | stock")
    symbol: str = Field(index=True, description="e.g., EURUSD, BTC/USD, AAPL")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    runs: list["Run"] = Relationship(back_populates="dataset")