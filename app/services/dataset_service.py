"""Dataset service - business logic for dataset management and ETL triggering."""

from pathlib import Path

from sqlmodel import Session, select

from app.core.config import settings
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.models.dataset import Dataset
from app.models.run import Run
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.run_repo import RunRepository
from app.repositories.record_repo import RecordRepository

logger = get_logger(__name__)


class DatasetService:
    """Service for dataset CRUD and ETL orchestration."""

    VALID_ASSET_CLASSES = ["forex", "crypto", "stock"]

    def __init__(self, session: Session):
        self.session = session
        self.dataset_repo = DatasetRepository(session)
        self.run_repo = RunRepository(session)
        self.record_repo = RecordRepository(session)

    def create_dataset(
        self, name: str, asset_class: str, symbol: str
    ) -> Dataset:
        """Create a new dataset."""
        # Validate asset class
        if asset_class not in self.VALID_ASSET_CLASSES:
            raise ValidationError(
                f"Invalid asset_class: {asset_class}. Must be one of {self.VALID_ASSET_CLASSES}",
                field_name="asset_class",
            )

        # Normalize symbol
        symbol = symbol.upper().strip()

        dataset = self.dataset_repo.create(name, asset_class, symbol)
        logger.info("dataset_created", dataset_id=dataset.id, name=name)
        return dataset

    def get_dataset(self, dataset_id: int) -> Dataset:
        """Get a dataset by ID."""
        return self.dataset_repo.get_by_id_or_raise(dataset_id)

    def list_datasets(self, limit: int = 100, offset: int = 0) -> list[Dataset]:
        """List all datasets."""
        return self.dataset_repo.list_all(limit, offset)

    def delete_dataset(self, dataset_id: int) -> None:
        """Delete a dataset and all its runs/records."""
        # Get all runs for this dataset
        runs = self.run_repo.list_by_dataset(dataset_id, limit=10000)

        # Delete all records for each run
        for run in runs:
            self.record_repo.delete_raw_by_run(run.id)
            self.record_repo.delete_cleaned_by_run(run.id)

        # Delete quality reports
        # (handled via cascade with runs for simplicity)

        # Delete runs
        for run in runs:
            self.session.delete(run)

        # Delete dataset
        self.dataset_repo.delete(dataset_id)
        logger.info("dataset_deleted", dataset_id=dataset_id)

    def create_run_from_upload(
        self,
        dataset_id: int,
        file_content: bytes,
        input_timezone: str = "UTC",
    ) -> Run:
        """Create a new run from an uploaded CSV file."""
        # Get dataset
        dataset = self.dataset_repo.get_by_id_or_raise(dataset_id)

        # Create run
        run = self.run_repo.create(
            dataset_id=dataset_id,
            input_file_path=None,  # Will be set after saving
            input_timezone=input_timezone,
        )

        # Save uploaded file to disk
        upload_dir = Path(settings.UPLOAD_DIR) / f"dataset_{dataset_id}" / f"run_{run.id}"
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / "input.csv"

        with open(file_path, "wb") as f:
            f.write(file_content)

        # Update run with file path
        run.input_file_path = str(file_path)
        self.session.flush()

        logger.info(
            "file_uploaded",
            dataset_id=dataset_id,
            run_id=run.id,
            file_path=str(file_path),
        )

        return run

    def get_run(self, run_id: int) -> Run:
        """Get a run by ID."""
        return self.run_repo.get_by_id_or_raise(run_id)

    def list_runs(self, dataset_id: int, limit: int = 100, offset: int = 0) -> list[Run]:
        """List runs for a dataset."""
        return self.run_repo.list_by_dataset(dataset_id, limit, offset)

    def retry_run(self, run_id: int) -> Run:
        """Retry a failed run by resetting its status and clearing old results."""
        run = self.run_repo.get_by_id_or_raise(run_id)

        # Only allow retry on failed runs
        if run.status != "failed":
            raise ValidationError(
                f"Cannot retry run with status: {run.status}. Only failed runs can be retried.",
                field_name="status",
            )

        # Delete old records
        self.record_repo.delete_raw_by_run(run_id)
        self.record_repo.delete_cleaned_by_run(run_id)

        # Delete old quality report
        from app.models.quality_report import QualityReport
        statement = select(QualityReport).where(QualityReport.run_id == run_id)
        old_report = self.session.exec(statement).first()
        if old_report:
            self.session.delete(old_report)

        # Reset run status
        run.status = "pending"
        run.error_message = None
        run.started_at = None
        run.completed_at = None
        run.total_rows = 0
        run.valid_rows = 0
        run.invalid_rows = 0
        self.session.flush()

        logger.info("run_reset_for_retry", run_id=run_id)
        return run