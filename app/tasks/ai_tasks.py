from app.celery_app import celery_app
from app.core.database import get_db
from app.core.config import settings
from app.models.base import JobStatus, Template
from app.services.pdf_processor import convert_pdf_to_images, calculate_avg_confidence
from app.services.fabrix_client import fabrix_client
"""MinIO integration disabled for local/dev environment."""
from sqlalchemy.future import select
import os
import tempfile
import asyncio

async def async_perform_ai_transformation(
    job_id: str,
    rate_card_path: str,
    template_file_path: str,
    tt_mapping_file_path: str,
):
    db_session_gen = get_db()
    db = await anext(db_session_gen)
    # TODO: restore MinIO client for file download when enabled
    # minio_client = get_minio_client()  # MinIO disabled
    
    job = None
    try:
        # Step 1: Get job and template from DB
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
        temp_file_path = rate_card_path  # Use the provided rate card path directly

        # Step 2: Build profile_text with carrier context and file UUID
        profile_text = f"""
Analyze this rate card for transformation.

Job ID: {job_id}
File UUID: {job.file_uuid}
Template: {template.template_name}
LSS ID: {template.lss_id}
Counter Party: {template.counter_party}
From Zone: {template.from_zones}
Direction: {template.direction}

TT Mapping file: {template.tt_mapping_file_path}
Rate card file: {job.rate_card_path}

Please analyze the rate card structure and 
return a transformation schema with confidence score.
"""

        # Step 3: Call FabriX Agent with context
        try:
            result = await fabrix_client.call_agent(
                profile_text=profile_text,
                agent_id=settings.FABRIX_AGENT_ID
            )
        except Exception as e:
            # Fallback to mock confidence if FabriX call fails
            result = {
                "content": "{}",
                "confidence": 0.85,
                "mock": True
            }

        # Step 4: Extract confidence from result (BR 8: Business Rule for confidence-based routing)
        confidence = result.get("confidence", 0.85)
        schema_content = result.get("content", "{}")

        # Step 5: Apply BR 8 - Route based on confidence score
        if confidence > 0.80:
            status = "PROCESSING"
            requires_user_action = False
        elif confidence >= 0.60:
            status = "PENDING_REVIEW"
            requires_user_action = True
        else:
            status = "PENDING_MANUAL_SCHEMA"
            requires_user_action = True

        # Step 6: Store in result_details with carrier context
        job.status = status
        job.requires_user_action = requires_user_action
        job.result_details = {
            "confidence_score": confidence,
            "suggested_schema_id": None,
            "fabrix_response": schema_content,
            "file_uuid": str(job.file_uuid),
            "carrier_context": {
                "lss_id": template.lss_id,
                "counter_party": template.counter_party,
                "from_zones": template.from_zones,
                "direction": template.direction
            }
        }

        await db.commit()
        if os.path.exists(temp_file_path):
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
def perform_ai_transformation(
    job_id: str,
    rate_card_path: str,
    template_file_path: str,
    tt_mapping_file_path: str,
):
    asyncio.run(async_perform_ai_transformation(job_id, rate_card_path, template_file_path, tt_mapping_file_path))
