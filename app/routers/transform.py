from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
"""MinIO integration disabled for local/dev environment."""
import uuid
import io

from app.core.database import get_db
from app.models.base import Template, JobStatus
from app.schemas.job import TransformRequest, TransformResponse
from app.services.validation import normalise_from_zones, generate_sha256
# MinIO import removed
from app.tasks.ai_tasks import perform_ai_transformation

router = APIRouter(prefix="/transform", tags=["Transformation"])

@router.post("/", status_code=status.HTTP_202_ACCEPTED, response_model=TransformResponse)
async def transform_rate_card(
    rate_card_file: UploadFile = File(...),
    request: TransformRequest = Depends(),
    db: AsyncSession = Depends(get_db),
    # minio_client: Minio = Depends(get_minio_client)  # MinIO disabled
):
    # --- Step 1: Perform file operations outside the DB transaction ---
    rate_card_content = await rate_card_file.read()
    rate_card_hash = generate_sha256(rate_card_content)
    job_id = str(uuid.uuid4())
    
    file_extension = rate_card_file.filename.split('.')[-1] if '.' in rate_card_file.filename else 'bin'
    rate_card_path = f"rate_cards/{job_id}/rate_card.{file_extension}"

    # MinIO disabled: Skipping file upload and bucket logic
    rate_card_path = f"rate_cards/{job_id}/rate_card.bin"  # Use a mock path
    # --- Step 2: Validate the generated path ---
    if not rate_card_path or not isinstance(rate_card_path, str):
        raise HTTPException(status_code=500, detail="Failed to generate a valid storage path for the rate card.")

    # --- Step 3: Perform database operations within the transaction ---
    async with db.begin():
        resolved_template = None
        normalised_zone = normalise_from_zones(request.from_zone)

        if request.template_id:
            query = select(Template).where(
                Template.uuid == request.template_id,
                Template.is_active == True,
                Template.deleted_at == None
            )
            result = await db.execute(query)
            template = result.scalars().first()
            if not template:
                raise HTTPException(status_code=404, detail=f"Active template with id {request.template_id} not found.")

            # Verify compatibility
            if (template.lss_id != request.lss_id or
                request.from_zone not in template.from_zones.split(',') or
                template.direction != request.direction):
                 raise HTTPException(status_code=400, detail="Provided metadata is not compatible with the specified template.")
            resolved_template = template
        else:
            # Fallback logic to find the best matching template
            query = select(Template).where(
                and_(
                    Template.lss_id == request.lss_id,
                    Template.from_zones.contains(normalised_zone),
                    Template.is_active == True
                )
            ).order_by(Template.version.desc())
            result = await db.execute(query)
            resolved_template = result.scalars().first()
        
        if not resolved_template:
            raise HTTPException(status_code=404, detail="No matching active template found.")

        # Add a debug print statement to verify the path
        print(f"DEBUG: rate_card_path is {rate_card_path}")

        # Create Job record with the validated rate_card_path
        new_job = JobStatus(
            job_id=job_id,
            template_id=resolved_template.uuid,
            status="QUEUED",
            user_type="user", # placeholder
            file_uuid=rate_card_hash,
            rate_card_path=rate_card_path
        )
        db.add(new_job)
        await db.flush()

    # --- Step 4: Trigger background task after successful transaction ---
    perform_ai_transformation.delay(
        job_id=job_id,
        rate_card_path=rate_card_path,
        template_file_path=resolved_template.template_file_path,
        tt_mapping_file_path=resolved_template.tt_mapping_file_path
    )


    return {"job_id": job_id, "template_id": resolved_template.uuid}
