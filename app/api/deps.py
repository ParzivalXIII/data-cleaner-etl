"""FastAPI dependencies for dependency injection."""

from typing import AsyncGenerator

from fastapi import Depends
from sqlmodel import Session

from app.core.database import get_session
from app.services.dataset_service import DatasetService


async def get_db_session() -> AsyncGenerator[Session, None]:
    """Provide a database session."""
    async for session in get_session():
        yield session


def get_dataset_service(
    session: Session = Depends(get_db_session),
) -> DatasetService:
    """Provide a DatasetService instance."""
    return DatasetService(session)