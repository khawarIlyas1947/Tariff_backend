from app.celery_app import celery_app
from app.core.database import get_db
from app.models.base import JobStatus
"""MinIO integration disabled for local/dev environment."""
from pdf2image import convert_from_path
from pdf2image.exceptions import PDFPageCountError
import os
import io

PDF_TEMP_DIR = "temp_pdfs"
RAW_PDF_BUCKET = "raw-pdfs"
VISION_TILES_BUCKET = "vision-tiles"

@celery_app.task(name="process_pdf_to_images")
def process_pdf_to_images(job_id: str, pdf_object_name: str):
    """
    Celery task to convert a PDF from MinIO into images and upload them back.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import os

    DATABASE_URL = os.getenv("DATABASE_URL", "").replace("postgresql+asyncpg", "postgresql")
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    job = db.query(JobStatus).filter(JobStatus.job_id == job_id).first()
    if not job:
        db.close()
        return

    local_pdf_path = os.path.join(PDF_TEMP_DIR, pdf_object_name)

    try:
        job.status = 'PROCESSING'
        db.commit()

        # MinIO disabled: Skipping file download

        try:
            images = convert_from_path(local_pdf_path, dpi=300)
        except PDFPageCountError:
            raise ValueError("Invalid or corrupted PDF file.")

        image_paths = []
        for i, image in enumerate(images):
            page_num = i + 1
            image_object_name = f"{job_id}/page_{page_num}.png"

            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()

            # MinIO disabled: Skipping file upload
            image_paths.append(f"disabled-minio://{VISION_TILES_BUCKET}/{image_object_name}")

        job.status = 'SUCCESS'
        if isinstance(job.result_details, dict):
            job.result_details['image_paths'] = image_paths
        else:
            job.result_details = {'image_paths': image_paths}

        db.commit()

    except Exception as e:
        job.status = 'FAILED'
        job.error_message = str(e)
        db.commit()
    finally:
        if os.path.exists(local_pdf_path):
            os.remove(local_pdf_path)
        db.close()
