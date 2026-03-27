from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session
import uuid
import os
import shutil

from app.core.database import get_db
from app.models.base import JobStatus
from app.tasks.vision_tasks import process_pdf_to_images
"""MinIO integration disabled for local/dev environment."""

router = APIRouter(prefix="/api/v1/vision", tags=["Vision"])

PDF_TEMP_DIR = "temp_pdfs"
RAW_PDF_BUCKET = "raw-pdfs"

@router.post("/extract", status_code=status.HTTP_202_ACCEPTED)
async def extract_from_pdf(
    email_address: str = Form(...),
    pdf_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Accepts a PDF, uploads it, and triggers a background task for processing.
    """
    if not pdf_file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDF is allowed.")

    os.makedirs(PDF_TEMP_DIR, exist_ok=True)
    
    file_uuid = str(uuid.uuid4())
    temp_file_path = os.path.join(PDF_TEMP_DIR, f"{file_uuid}_{pdf_file.filename}")

    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(pdf_file.file, buffer)

        # MinIO disabled: Skipping file upload

        job_id = str(uuid.uuid4())
        
        # Create a job status record
        new_job = JobStatus(
            job_id=job_id,
            user_type="user", # Placeholder, could be derived from auth
            file_uuid=file_uuid,
            status='PENDING',
            result_details={"email": email_address, "requires_user_action": False}
        )
        db.add(new_job)
        db.commit()
        db.refresh(new_job)

        # Trigger the Celery task
        process_pdf_to_images.delay(
            job_id=job_id,
            pdf_object_name=os.path.basename(temp_file_path)
        )

        return {"job_id": job_id, "status": "PENDING"}

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during file processing: {str(e)}"
        )
    finally:
        # The temp file is left for the Celery worker to access
        # A separate cleanup mechanism would be needed for robust cleanup
        pass
