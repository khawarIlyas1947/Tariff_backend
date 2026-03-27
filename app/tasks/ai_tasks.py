from app.celery_app import celery_app
from app.core.database import get_db
from app.models.base import JobStatus, Template
from app.services.pdf_processor import extract_text_with_boxes, calculate_avg_confidence
"""MinIO integration disabled for local/dev environment."""
from sqlalchemy.future import select
import os
import tempfile
import asyncio

async def async_perform_ai_transformation(job_id: str):
    db_session_gen = get_db()
    db = await anext(db_session_gen)
    # minio_client = get_minio_client()  # MinIO disabled
    
    job = None
    try:
        # Get job and template details
        job_result = await db.execute(select(JobStatus).where(JobStatus.job_id == job_id))
        job = job_result.scalars().first()
        if not job:
            return

        template_result = await db.execute(select(Template).where(Template.uuid == job.template_id))
        template = template_result.scalars().first()
        if not template:
            job.status = "FAILED"
            job.error_message = "Template not found."
            await db.commit()
            return

        # MinIO disabled: Skipping file download
        temp_file_path = job.rate_card_path  # Use as-is or mock path

        if job.rate_card_path.lower().endswith('.pdf'):
            extracted_data = extract_text_with_boxes(temp_file_path)
            avg_confidence = calculate_avg_confidence(extracted_data)

            job.result_details = {
                "extraction_metadata": {
                    "avg_confidence": avg_confidence,
                    "data": extracted_data
                }
            }

            if avg_confidence < 80:
                job.status = 'PENDING_REVIEW'
                job.requires_user_action = True
                await db.commit()
                os.unlink(temp_file_path)
                return
        
        # Simulate AI transformation for Excel or high-confidence PDF
        job.status = "COMPLETED"
        await db.commit()
        os.unlink(temp_file_path)

    except Exception as e:
        if job:
            job.status = "FAILED"
            job.error_message = str(e)
            await db.commit()
    finally:
        if db:
            await db.close()

@celery_app.task
def perform_ai_transformation(job_id: str):
    asyncio.run(async_perform_ai_transformation(job_id))
