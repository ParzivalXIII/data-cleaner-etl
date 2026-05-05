"""Data access API routes - raw, cleaned, dropped records and reports."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.api.deps import get_db_session
from app.api.schemas import (
    PaginatedResponse,
    RawRecordResponse,
    CleanedRecordResponse,
    QualityReportResponse,
)
from app.repositories.run_repo import RunRepository
from app.repositories.record_repo import RecordRepository

router = APIRouter(prefix="/api/v1/runs", tags=["Data"])


def _get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(100, ge=1, le=1000, description="Items per page"),
) -> tuple[int, int]:
    offset = (page - 1) * page_size
    return page, page_size


@router.get("/{run_id}/raw", response_model=PaginatedResponse)
def get_raw_records(
    run_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    session: Session = Depends(get_db_session),
) -> PaginatedResponse:
    """Get raw records for a run (paginated)."""
    # Verify run exists
    run_repo = RunRepository(session)
    run = run_repo.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    # Get records
    record_repo = RecordRepository(session)
    total = record_repo.count_raw_by_run(run_id)
    records = record_repo.list_raw_by_run(run_id, page_size, (page - 1) * page_size)

    items = [RawRecordResponse.model_validate(r) for r in records]
    next_page = page + 1 if (page * page_size) < total else None

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        next_page=next_page,
    )


@router.get("/{run_id}/cleaned", response_model=PaginatedResponse)
def get_cleaned_records(
    run_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    session: Session = Depends(get_db_session),
) -> PaginatedResponse:
    """Get cleaned records for a run (paginated)."""
    # Verify run exists
    run_repo = RunRepository(session)
    run = run_repo.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    # Get records
    record_repo = RecordRepository(session)
    total = record_repo.count_cleaned_by_run(run_id)
    records = record_repo.list_cleaned_by_run(run_id, page_size, (page - 1) * page_size)

    items = [CleanedRecordResponse.model_validate(r) for r in records]
    next_page = page + 1 if (page * page_size) < total else None

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        next_page=next_page,
    )


@router.get("/{run_id}/dropped", response_model=PaginatedResponse)
def get_dropped_records(
    run_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    session: Session = Depends(get_db_session),
) -> PaginatedResponse:
    """Get dropped records for a run (paginated)."""
    # Verify run exists
    run_repo = RunRepository(session)
    run = run_repo.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    # Get records
    record_repo = RecordRepository(session)
    total = len(record_repo.list_dropped_by_run(run_id, limit=10000))
    records = record_repo.list_dropped_by_run(run_id, page_size, (page - 1) * page_size)

    items = [CleanedRecordResponse.model_validate(r) for r in records]
    next_page = page + 1 if (page * page_size) < total else None

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        next_page=next_page,
    )


@router.get("/{run_id}/report", response_model=QualityReportResponse)
def get_quality_report(
    run_id: int,
    session: Session = Depends(get_db_session),
) -> QualityReportResponse:
    """Get quality report for a run."""
    # Verify run exists
    run_repo = RunRepository(session)
    run = run_repo.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    # Get report
    from app.models.quality_report import QualityReport

    report = session.exec(
        select(QualityReport).where(QualityReport.run_id == run_id)
    ).first()

    if not report:
        raise HTTPException(
            status_code=404,
            detail=f"No quality report found for run {run_id}. Run may not be completed.",
        )

    return QualityReportResponse.model_validate(report)