from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from fastapi import HTTPException
from datetime import datetime
import uuid

from app.models.base import JobStatus
from app.schemas.job import JobStatusUpdate


async def get_job_status_by_job_id(db: AsyncSession, job_id: str) -> JobStatus:
    """
    Retrieves a job status by its job_id.
    """
    stmt = select(JobStatus).where(JobStatus.job_id == job_id)
    result = await db.execute(stmt)
    job_status = result.scalars().first()
    if not job_status:
        raise HTTPException(status_code=404, detail="JobStatus not found")
    return job_status


async def update_job_status(db: AsyncSession, job_id: str, update_data: JobStatusUpdate) -> JobStatus:
    """
    Updates a job status's attributes.
    """
    job_status = await get_job_status_by_job_id(db, job_id)
    update_dict = update_data.dict(exclude_unset=True)

    for key, value in update_dict.items():
        setattr(job_status, key, value)

    job_status.updated_at = datetime.utcnow()
    db.add(job_status)
    await db.commit()
    await db.refresh(job_status)
    return job_status


async def delete_job_status(db: AsyncSession, job_id: str):
    """
    Deletes a job status.
    """
    job_status = await get_job_status_by_job_id(db, job_id)
    await db.delete(job_status)
    await db.commit()
    return
