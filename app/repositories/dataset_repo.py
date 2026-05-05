"""Dataset repository - data access layer for datasets."""

from typing import Optional

from sqlmodel import Session, select, func

from app.models.dataset import Dataset
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger

logger = get_logger(__name__)


class DatasetRepository:
    """Repository for Dataset CRUD operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, name: str, asset_class: str, symbol: str) -> Dataset:
        """Create a new dataset."""
        dataset = Dataset(
            name=name,
            asset_class=asset_class,
            symbol=symbol,
        )
        self.session.add(dataset)
        self.session.flush()
        logger.info("dataset_created", dataset_id=dataset.id, name=name)
        return dataset

    def get_by_id(self, dataset_id: int) -> Optional[Dataset]:
        """Get a dataset by ID."""
        return self.session.get(Dataset, dataset_id)

    def get_by_id_or_raise(self, dataset_id: int) -> Dataset:
        """Get a dataset by ID or raise NotFoundError."""
        dataset = self.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundError("Dataset", dataset_id)
        return dataset

    def list_all(self, limit: int = 100, offset: int = 0) -> list[Dataset]:
        """List all datasets with pagination."""
        statement = select(Dataset).order_by(Dataset.created_at.desc()).limit(limit).offset(offset)
        return list(self.session.exec(statement).all())

    def count(self) -> int:
        """Count total datasets."""
        return self.session.exec(select(func.count(Dataset.id))).one()

    def delete(self, dataset_id: int) -> None:
        """Delete a dataset."""
        dataset = self.get_by_id_or_raise(dataset_id)
        self.session.delete(dataset)
        logger.info("dataset_deleted", dataset_id=dataset_id)