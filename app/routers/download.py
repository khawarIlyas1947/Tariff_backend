from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os

from app.core.database import get_db
from app.services import job_service

router = APIRouter(tags=["Download"])


async def _download_job_output_impl(
    job_id: str,
    trim_zip: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Download the completed output file for a given job."""
    job_status = await job_service.get_job_status_by_job_id(db, job_id)

    if job_status.status != "COMPLETED":
        raise HTTPException(status_code=400, detail="Job not completed yet")

    output_file_path = job_status.output_file_path
    if not output_file_path or not os.path.exists(output_file_path):
        raise HTTPException(status_code=404, detail="Output file not found")

    response = FileResponse(
        path=output_file_path,
        filename=os.path.basename(output_file_path),
    )
    if trim_zip:
        response.headers["X-Trim-Zip-Requested"] = "true"
    return response


@router.get("/download/{job_id}")
async def download_job_output(
    job_id: str,
    trim_zip: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Download the output file for a completed job."""
    return await _download_job_output_impl(job_id=job_id, trim_zip=trim_zip, db=db)
