from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from app.core.database import get_db
from app.schemas.job import JobStatusUpdate, JobStatusResponse
from app.services import job_service

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/{job_id}", response_model=JobStatusResponse)
async def read_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Retrieve a single job status by its job_id.
    """
    job_status = await job_service.get_job_status_by_job_id(db, job_id)
    return job_status


@router.patch("/{job_id}", response_model=JobStatusResponse)
async def update_job_status_endpoint(
    job_id: str,
    job_update: JobStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update a job status.
    """
    updated_job = await job_service.update_job_status(
        db, job_id, job_update
    )
    return updated_job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job_status_endpoint(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a job status.
    """
    await job_service.delete_job_status(db, job_id)
    return
