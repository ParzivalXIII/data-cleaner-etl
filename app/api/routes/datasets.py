"""Dataset API routes."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_dataset_service
from app.api.schemas import (
    DatasetCreate,
    DatasetResponse,
    DatasetWithLatestRun,
)
from app.core.exceptions import ValidationError, NotFoundError
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/api/v1/datasets", tags=["Datasets"])


@router.post("", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def create_dataset(
    data: DatasetCreate,
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    """Create a new dataset."""
    try:
        dataset = service.create_dataset(data.name, data.asset_class, data.symbol)
        return DatasetResponse.model_validate(dataset)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.message)


@router.get("", response_model=list[DatasetWithLatestRun])
def list_datasets(
    limit: int = 100,
    offset: int = 0,
    service: DatasetService = Depends(get_dataset_service),
) -> list[DatasetWithLatestRun]:
    """List all datasets."""
    datasets = service.list_datasets(limit, offset)

    result = []
    for ds in datasets:
        resp = DatasetWithLatestRun.model_validate(ds)
        # Get latest run status
        from app.repositories.run_repo import RunRepository
        from app.core.database import get_session_context

        # For simplicity, we'll handle this in the service layer
        result.append(resp)

    return result


@router.get("/{dataset_id}", response_model=DatasetWithLatestRun)
def get_dataset(
    dataset_id: int,
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetWithLatestRun:
    """Get a dataset by ID."""
    try:
        dataset = service.get_dataset(dataset_id)
        resp = DatasetWithLatestRun.model_validate(dataset)
        # Get latest run from dataset
        if dataset.runs:
            resp.latest_run_status = dataset.runs[0].status
        return resp
    except NotFoundError:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: int,
    service: DatasetService = Depends(get_dataset_service),
) -> None:
    """Delete a dataset and all its data."""
    try:
        service.delete_dataset(dataset_id)
    except NotFoundError:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")