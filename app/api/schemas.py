"""Pydantic schemas for API request/response models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.models.run import Run


# ==================== Dataset Schemas ====================


class DatasetCreate(BaseModel):
    """Request schema for creating a dataset."""

    name: str = Field(..., min_length=1, max_length=255, description="Dataset name")
    asset_class: str = Field(..., description="forex | crypto | stock")
    symbol: str = Field(..., min_length=1, max_length=50, description="Trading symbol")

    @field_validator("asset_class")
    @classmethod
    def validate_asset_class(cls, v: str) -> str:
        if v not in ["forex", "crypto", "stock"]:
            raise ValueError("asset_class must be one of: forex, crypto, stock")
        return v

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        return v.upper().strip()


class DatasetResponse(BaseModel):
    """Response schema for a dataset."""

    id: int
    name: str
    asset_class: str
    symbol: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DatasetWithLatestRun(DatasetResponse):
    """Dataset with latest run status."""

    latest_run_status: str | None = None


# ==================== Run Schemas ====================


class RunCreate(BaseModel):
    """Request schema for creating a run (upload)."""

    input_timezone: str = Field(default="UTC", description="Timezone of input timestamps")


class RunResponse(BaseModel):
    """Response schema for a run."""

    id: int
    dataset_id: int
    status: str
    input_file_path: str | None
    input_timezone: str
    error_message: str | None
    total_rows: int
    valid_rows: int
    invalid_rows: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RunWithProgress(RunResponse):
    """Run with calculated progress percentage."""

    progress: float = 0.0

    @classmethod
    def from_run(cls, run: Run) -> "RunWithProgress":
        data = run.model_dump()
        progress = 0.0
        if run.status == "completed":
            progress = 100.0
        elif run.status in ["parsing", "validating", "transforming", "writing"]:
            # Rough estimate based on status
            status_progress = {
                "parsing": 20,
                "validating": 50,
                "transforming": 80,
                "writing": 95,
            }
            progress = status_progress.get(run.status, 0)
        elif run.status == "failed":
            progress = 100.0
        data["progress"] = progress
        return cls(**data)


# ==================== Record Schemas ====================


class RawRecordResponse(BaseModel):
    """Response schema for a raw record."""

    id: int
    row_index: int
    timestamp: str
    symbol: str
    asset_class: str
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    volume: float | None
    bid: float | None
    ask: float | None
    spread: float | None
    adjusted_close: float | None
    source: str | None
    venue: str | None

    model_config = {"from_attributes": True}


class CleanedRecordResponse(BaseModel):
    """Response schema for a cleaned record."""

    id: int
    row_index: int
    timestamp: datetime
    symbol: str
    asset_class: str
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    volume: float | None
    bid: float | None
    ask: float | None
    spread: float | None
    adjusted_close: float | None
    source: str | None
    venue: str | None
    cleaning_action: str
    cleaning_reason: str | None

    model_config = {"from_attributes": True}


# ==================== Pagination Schemas ====================


class PaginatedResponse(BaseModel):
    """Generic paginated response."""

    items: list[Any]
    total: int
    page: int
    page_size: int
    next_page: int | None = None


# ==================== Quality Report Schemas ====================


class QualityReportResponse(BaseModel):
    """Response schema for a quality report."""

    run_id: int
    summary: dict[str, Any]
    issue_breakdown: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}