"""Run API routes - upload, status polling, retry."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, BackgroundTasks


from app.api.deps import get_dataset_service
from app.api.schemas import RunCreate, RunResponse, RunWithProgress
from app.core.exceptions import NotFoundError, ValidationError
from app.services.dataset_service import DatasetService
from app.services.etl_pipeline import run_etl_pipeline

router = APIRouter(prefix="/api/v1", tags=["Runs"])


@router.post(
    "/datasets/{dataset_id}/runs",
    response_model=RunResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_run(
    dataset_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="CSV file to upload"),
    data: RunCreate = RunCreate(),
    service: DatasetService = Depends(get_dataset_service),
) -> RunResponse:
    """Upload a CSV file and create a new run."""
    # Validate file type
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    # Read file content
    content = await file.read()

    # Check file is not empty
    if not content:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    # Create run from upload
    try:
        run = service.create_run_from_upload(
            dataset_id, content, data.input_timezone
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.message)

    # Trigger ETL pipeline in background
    from app.core.database import get_session_context

    async def run_etl():
        async with get_session_context() as session:
            run_etl_pipeline(session, run.id)

    background_tasks.add_task(run_etl)

    return RunResponse.model_validate(run)


@router.get("/runs/{run_id}", response_model=RunWithProgress)
def get_run(
    run_id: int,
    service: DatasetService = Depends(get_dataset_service),
) -> RunWithProgress:
    """Get run status and details."""
    try:
        run = service.get_run(run_id)
        return RunWithProgress.from_run(run)
    except NotFoundError:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")


@router.post("/runs/{run_id}/retry", response_model=RunResponse)
def retry_run(
    run_id: int,
    background_tasks: BackgroundTasks,
    service: DatasetService = Depends(get_dataset_service),
) -> RunResponse:
    """Retry a failed run."""
    try:
        run = service.retry_run(run_id)
    except NotFoundError:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.message)

    # Trigger ETL pipeline in background
    from app.core.database import get_session_context

    async def run_etl():
        async with get_session_context() as session:
            run_etl_pipeline(session, run_id)

    background_tasks.add_task(run_etl)

    return RunResponse.model_validate(run)