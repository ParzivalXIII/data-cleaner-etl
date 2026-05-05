"""Run SQLModel table definition."""

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel, Relationship


class Run(SQLModel, table=True):
    """An ETL run represents a single processing of a dataset."""

    __tablename__ = "runs"

    # Primary key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Foreign key to Dataset
    dataset_id: int = Field(
        foreign_key="datasets.id", index=True, description="Parent dataset"
    )

    # Status tracking
    status: str = Field(
        default="pending",
        description="pending | parsing | validating | transforming | writing | completed | failed",
    )
    input_file_path: Optional[str] = Field(default=None)
    input_timezone: str = Field(default="UTC")

    # Error tracking
    error_message: Optional[str] = Field(default=None)

    # Statistics
    total_rows: int = Field(default=0)
    valid_rows: int = Field(default=0)
    invalid_rows: int = Field(default=0)

    # Timestamps
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship
    dataset: "Dataset" = Relationship(back_populates="runs")