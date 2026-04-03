from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional, List

from app.core.database import get_db
from app.models.base import JobStatus
from app.schemas.job import JobStatusUpdate, JobStatusResponse, JobSchemaActionRequest
from app.services import job_service

router = APIRouter(tags=["Jobs"])


@router.get("/", response_model=List[JobStatusResponse])
async def list_jobs(
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """
    List all jobs with optional status filter.
    """
    stmt = select(JobStatus).order_by(
        JobStatus.created_at.desc()
    ).limit(limit)
    
    if status_filter:
        stmt = stmt.where(JobStatus.status == status_filter)
    
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    
    response = []
    for job in jobs:
        details = job.result_details or {}
        response.append(JobStatusResponse(
            job_id=job.job_id,
            template_id=job.template_id,
            status=job.status,
            requires_user_action=job.requires_user_action,
            confidence_score=details.get("confidence_score"),
            suggested_schema_id=details.get("suggested_schema_id"),
            master_data=details.get("master_data"),
            error_message=job.error_message,
            created_at=job.created_at,
            updated_at=job.updated_at,
        ))
    return response


@router.get("/{job_id}", response_model=JobStatusResponse)
async def read_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Retrieve a single job status by its job_id.
    """
    job_status = await job_service.get_job_status_by_job_id(db, job_id)
    details = job_status.result_details or {}
    return JobStatusResponse(
        job_id=job_status.job_id,
        template_id=job_status.template_id,
        status=job_status.status,
        requires_user_action=job_status.requires_user_action,
        confidence_score=details.get("confidence_score"),
        suggested_schema_id=details.get("suggested_schema_id"),
        master_data=details.get("master_data"),
        error_message=job_status.error_message,
        created_at=job_status.created_at,
        updated_at=job_status.updated_at,
    )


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


@router.post("/transform/{job_id}/schema", response_model=JobStatusResponse)
async def transform_schema_action(
    job_id: str,
    schema_action: JobSchemaActionRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Handle schema selection workflow for a transform job.
    """
    updated_job = await job_service.handle_schema_action(
        db,
        job_id,
        schema_action.action,
        schema_action.schema_id,
    )
    return updated_job
