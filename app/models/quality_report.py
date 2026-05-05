"""QualityReport SQLModel table definition - cleaning report per run."""

from datetime import datetime
from typing import Any, Optional

from sqlmodel import Field, JSON, SQLModel


class QualityReport(SQLModel, table=True):
    """Quality report summarizing cleaning results for a run."""

    __tablename__ = "quality_reports"

    # Primary key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Foreign key to Run (unique - one report per run)
    run_id: int = Field(
        foreign_key="runs.id", unique=True, index=True, description="Parent run"
    )

    # Summary counts (JSON)
    summary: dict[str, Any] = Field(
        default=None,
        sa_type=JSON,
        description="JSON: counts of each issue type",
    )

    # Detailed breakdown (JSON)
    issue_breakdown: dict[str, Any] = Field(
        default=None,
        sa_type=JSON,
        description="JSON: per-issue-type details",
    )

    # Created timestamp
    created_at: datetime = Field(default_factory=datetime.utcnow)