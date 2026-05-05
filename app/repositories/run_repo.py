"""Run repository - data access layer for ETL runs."""

from typing import Optional
from datetime import datetime

from sqlmodel import Session, select, func

from app.models.run import Run
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger

logger = get_logger(__name__)


class RunRepository:
    """Repository for Run CRUD operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(
        self,
        dataset_id: int,
        input_file_path: Optional[str] = None,
        input_timezone: str = "UTC",
    ) -> Run:
        """Create a new run."""
        run = Run(
            dataset_id=dataset_id,
            input_file_path=input_file_path,
            input_timezone=input_timezone,
            status="pending",
        )
        self.session.add(run)
        self.session.flush()
        logger.info("run_created", run_id=run.id, dataset_id=dataset_id)
        return run

    def get_by_id(self, run_id: int) -> Optional[Run]:
        """Get a run by ID."""
        return self.session.get(Run, run_id)

    def get_by_id_or_raise(self, run_id: int) -> Run:
        """Get a run by ID or raise NotFoundError."""
        run = self.get_by_id(run_id)
        if not run:
            raise NotFoundError("Run", run_id)
        return run

    def list_by_dataset(
        self, dataset_id: int, limit: int = 100, offset: int = 0
    ) -> list[Run]:
        """List runs for a dataset."""
        statement = (
            select(Run)
            .where(Run.dataset_id == dataset_id)
            .order_by(Run.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    def update_status(
        self,
        run_id: int,
        status: str,
        error_message: Optional[str] = None,
        started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        total_rows: Optional[int] = None,
        valid_rows: Optional[int] = None,
        invalid_rows: Optional[int] = None,
    ) -> Run:
        """Update run status and statistics."""
        run = self.get_by_id_or_raise(run_id)
        run.status = status
        if error_message is not None:
            run.error_message = error_message
        if started_at is not None:
            run.started_at = started_at
        if completed_at is not None:
            run.completed_at = completed_at
        if total_rows is not None:
            run.total_rows = total_rows
        if valid_rows is not None:
            run.valid_rows = valid_rows
        if invalid_rows is not None:
            run.invalid_rows = invalid_rows
        self.session.flush()
        logger.info("run_status_updated", run_id=run_id, status=status)
        return run

    def get_latest_by_dataset(self, dataset_id: int) -> Optional[Run]:
        """Get the most recent run for a dataset."""
        statement = (
            select(Run)
            .where(Run.dataset_id == dataset_id)
            .order_by(Run.created_at.desc())
            .limit(1)
        )
        return self.session.exec(statement).first()

    def count_by_dataset(self, dataset_id: int) -> int:
        """Count runs for a dataset."""
        return self.session.exec(
            select(func.count(Run.id)).where(Run.dataset_id == dataset_id)
        ).one()