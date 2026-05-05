"""Record repository - data access layer for raw and cleaned records."""


from sqlmodel import Session, select, func

from app.models.raw_record import RawRecord
from app.models.cleaned_record import CleanedRecord
from app.core.logging import get_logger

logger = get_logger(__name__)


class RecordRepository:
    """Repository for raw and cleaned record operations."""

    def __init__(self, session: Session):
        self.session = session

    # ==================== RAW RECORDS ====================

    def create_raw_records(self, records: list[RawRecord]) -> int:
        """Bulk insert raw records."""
        self.session.add_all(records)
        self.session.flush()
        return len(records)

    def count_raw_by_run(self, run_id: int) -> int:
        """Count raw records for a run."""
        return self.session.exec(
            select(func.count(RawRecord.id)).where(RawRecord.run_id == run_id)
        ).one()

    def list_raw_by_run(
        self, run_id: int, limit: int = 100, offset: int = 0
    ) -> list[RawRecord]:
        """List raw records for a run."""
        statement = (
            select(RawRecord)
            .where(RawRecord.run_id == run_id)
            .order_by(RawRecord.row_index)
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    def delete_raw_by_run(self, run_id: int) -> int:
        """Delete all raw records for a run. Returns count deleted."""
        statement = select(RawRecord).where(RawRecord.run_id == run_id)
        records = list(self.session.exec(statement).all())
        count = len(records)
        for record in records:
            self.session.delete(record)
        self.session.flush()
        return count

    # ==================== CLEANED RECORDS ====================

    def create_cleaned_records(self, records: list[CleanedRecord]) -> int:
        """Bulk insert cleaned records."""
        self.session.add_all(records)
        self.session.flush()
        return len(records)

    def count_cleaned_by_run(self, run_id: int) -> int:
        """Count cleaned records for a run."""
        return self.session.exec(
            select(func.count(CleanedRecord.id)).where(CleanedRecord.run_id == run_id)
        ).one()

    def list_cleaned_by_run(
        self, run_id: int, limit: int = 100, offset: int = 0
    ) -> list[CleanedRecord]:
        """List cleaned records for a run."""
        statement = (
            select(CleanedRecord)
            .where(CleanedRecord.run_id == run_id)
            .order_by(CleanedRecord.row_index)
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    def list_dropped_by_run(
        self, run_id: int, limit: int = 100, offset: int = 0
    ) -> list[CleanedRecord]:
        """List dropped records for a run."""
        statement = (
            select(CleanedRecord)
            .where(CleanedRecord.run_id == run_id)
            .where(CleanedRecord.cleaning_action == "dropped")
            .order_by(CleanedRecord.row_index)
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.exec(statement).all())

    def delete_cleaned_by_run(self, run_id: int) -> int:
        """Delete all cleaned records for a run. Returns count deleted."""
        statement = select(CleanedRecord).where(CleanedRecord.run_id == run_id)
        records = list(self.session.exec(statement).all())
        count = len(records)
        for record in records:
            self.session.delete(record)
        self.session.flush()
        return count