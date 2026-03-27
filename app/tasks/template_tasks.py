from app.celery_app import celery_app
from app.services.validator_service import TemplateValidator
from app.services.template_service import (
    check_for_existing_template,
    soft_delete_template,
    create_template_metadata,
)
"""MinIO integration disabled for local/dev environment."""
from app.core.database import get_db
from app.models.base import JobStatus
import os
import pandas as pd

@celery_app.task(name="process_template_upload")
def process_template_upload(job_id: str, temp_file_path: str, overwrite_confirmed: bool, uploaded_by: str):
    """
    Celery task to process a template file upload.
    """
    db_session_gen = get_db()
    db = next(db_session_gen)
    
    job = db.query(JobStatus).filter(JobStatus.job_id == job_id).first()
    if not job:
        # Cannot proceed without a job record
        return

    try:
        job.status = 'PROCESSING'
        db.commit()

        validator = TemplateValidator(temp_file_path)
        if not validator.validate():
            job.status = 'FAILED'
            job.error_message = 'Validation Failed'
            job.result_details = validator.get_errors()
            db.commit()
            return

        # --- Validation Passed ---
        df = validator.df
        first_row = df.iloc[0]
        lss_id = first_row.get('LSS ID')
        from_zone = first_row.get('To Zone') # Assuming 'To Zone' is the correct field for from_zone logic

        existing_template = check_for_existing_template(db, lss_id, from_zone)

        if existing_template and not overwrite_confirmed:
            job.status = 'FAILED'
            job.error_message = 'DUPLICATE_WARNING'
            job.result_details = {"message": "A template with the same LSS ID and To Zone already exists."}
            db.commit()
            return

        if existing_template and overwrite_confirmed:
            soft_delete_template(db, existing_template.id)

        # MinIO disabled: Skipping file upload
        file_uuid = os.path.basename(temp_file_path)

        # Create new metadata record
        template_data = first_row.to_dict()
        create_template_metadata(db, template_data, file_uuid, uploaded_by)

        job.status = 'SUCCESS'
        db.commit()

    except Exception as e:
        job.status = 'FAILED'
        job.error_message = str(e)
        db.commit()
    finally:
        # Clean up the temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        db.close()
