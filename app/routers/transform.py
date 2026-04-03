from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, or_
"""MinIO integration disabled for local/dev environment."""
import uuid
import io
from typing import Optional

from app.core.database import get_db
from app.models.base import Template, JobStatus
from app.schemas.job import TransformResponse, TransformPrecheckResponse
from app.services.validation import normalise_from_zones, generate_sha256
from app.services.audit_service import log_audit
from app.services.fabrix_client import fabrix_client
# MinIO import removed
from app.tasks.ai_tasks import perform_ai_transformation

router = APIRouter(tags=["Transformation"])

@router.post("/", status_code=status.HTTP_202_ACCEPTED, response_model=TransformResponse)
async def transform_rate_card(
    rate_card_file: UploadFile = File(...),
    lss_id: str = Form(...),
    counter_party: str = Form(...),
    from_zone: str = Form(...),
    billto_biz_unit_id: str = Form(...),
    billto_pay_id: str = Form(...),
    direction: str = Form(...),
    transport_type: str = Form(...),
    email_address: EmailStr = Form(...),
    template_id: Optional[uuid.UUID] = Form(None),
    biz_type: str = Form(...),
    service_id: str = Form(...),
    bill_pay_ccd: str = Form("AP"),
    db: AsyncSession = Depends(get_db),
    # minio_client: Minio = Depends(get_minio_client)  # MinIO disabled
):
    # GROUP 3: Validate master data fields from General User
    allowed_biz_types = ["EX", "LD", "WM", "IM"]
    if not biz_type or biz_type.upper() not in allowed_biz_types:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Business Type must be one of: EX, LD, WM, IM"
        )
    
    if not service_id or not isinstance(service_id, str) or not service_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'service_id' is missing or empty."
        )
    
    # bill_pay_ccd defaults to "AP" if not provided (already handled in form parameter)
    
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
        normalised_zone = normalise_from_zones(from_zone)
        template_match_status = "partial"

        if template_id:
            query = select(Template).where(
                Template.uuid == template_id,
                Template.is_active == True,
                Template.deleted_at == None
            )
            result = await db.execute(query)
            template = result.scalars().first()
            if not template:
                raise HTTPException(status_code=404, detail=f"Active template with id {template_id} not found.")

            # Verify compatibility
            if (template.lss_id != lss_id or
                from_zone not in template.from_zones.split(',') or
                template.direction != direction):
                 raise HTTPException(status_code=400, detail="Provided metadata is not compatible with the specified template.")
            resolved_template = template
            template_match_status = "exact"
        else:
            # Fallback logic to find the best matching template
            zone_filter = or_(
                Template.from_zones == normalised_zone,
                Template.from_zones.op('~')(f'(^|,)\\s*{normalised_zone}\\s*(,|$)')
            )
            query = select(Template).where(
                and_(
                    Template.lss_id == lss_id,
                    zone_filter,
                    Template.is_active == True
                )
            ).order_by(Template.version.desc())
            result = await db.execute(query)
            resolved_template = result.scalars().first()
            template_match_status = "partial"
        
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
            rate_card_path=rate_card_path,
            result_details={
                "master_data": {
                    "biz_type": biz_type.upper(),
                    "service_id": service_id,
                    "bill_pay_ccd": bill_pay_ccd
                }
            }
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

    # Log audit trail for transformation request
    await log_audit(
        db=db,
        action="TRANSFORM",
        performed_by=str(email_address),
        entity_type="job",
        entity_id=new_job.id
    )

    return {
        "job_id": job_id,
        "status": "queued",
        "template_id": resolved_template.uuid,
        "template_match_status": template_match_status,
        "message": "Processing started",
    }


@router.post("/{job_id}/precheck", status_code=status.HTTP_200_OK, response_model=TransformPrecheckResponse)
async def precheck_rate_card(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Pre-check a rate card transformation using FabriX AI.
    
    This endpoint validates the rate card structure and content
    before actual transformation, providing confidence scores
    and early error detection.
    
    Returns precheck status: valid, warning, or error.
    """
    # Get job from database
    result = await db.execute(
        select(JobStatus).where(JobStatus.job_id == job_id)
    )
    job = result.scalars().first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    # Get rate card path
    rate_card_path = job.rate_card_path
    if not rate_card_path:
        raise HTTPException(status_code=400, detail="Rate card path not available for this job")
    
    try:
        # Read rate card content for precheck
        # Note: In production, would read from MinIO/storage
        # For now, using mock data since we don't have persistent storage
        precheck_text = f"Rate card evaluation for job {job_id}: {rate_card_path}"
        
        # Call FabriX AI client for precheck
        result_dict = await fabrix_client.call_agent(
            profile_text=precheck_text,
            agent_id=None  # Uses default from config
        )
        
        # Parse response
        confidence = result_dict.get("confidence", 0.5)
        is_mock = result_dict.get("mock", False)
        
        # Determine precheck status based on confidence
        if is_mock or confidence < 0.5:
            precheck_status = "warning"
            message = "Rate card quality is uncertain - manual review recommended"
        elif confidence >= 0.85:
            precheck_status = "valid"
            message = "Rate card passed pre-check validation"
        else:
            precheck_status = "warning"
            message = "Rate card has potential issues - review recommended"
        
        return {
            "job_id": job_id,
            "precheck_status": precheck_status,
            "confidence": confidence,
            "message": message,
            "details": {
                "ai_response": result_dict.get("content", "{}"),
                "is_mock": is_mock
            }
        }
    
    except Exception as exc:
        # Log error but return graceful response
        return {
            "job_id": job_id,
            "precheck_status": "error",
            "confidence": 0.0,
            "message": f"Pre-check failed: {str(exc)}",
            "details": {"error": str(exc)}
        }
