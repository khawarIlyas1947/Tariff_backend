from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
"""MinIO integration disabled for local/dev environment."""
import uuid
import io
from typing import List

from app.core.database import get_db
from app.models.base import Template
from app.schemas.template import TemplateUploadResponse, TemplateCreate, TemplateUpdate, TemplateResponse, TemplateListItem
from app.services import template_service
from app.services.template_service import create_template, update_template, soft_delete_template
from app.services.validation import validate_template_mapping, normalise_from_zones, generate_sha256
# MinIO import removed

router = APIRouter(prefix="/templates", tags=["Templates"])

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TemplateUploadResponse)
async def upload_template(
    template_name: str = Form(...),
    email: EmailStr = Form(...),
    lss_id: str = Form(...),
    counter_party: str = Form(...),
    from_zone: str = Form(...),
    direction: str = Form(...),
    billto_biz_unit_id: str = Form(None),
    billto_pay_id: str = Form(None),
    overwrite_confirmed: bool = Form(False),
    template_file: UploadFile = File(...),
    tt_mapping_file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    # minio_client: Minio = Depends(get_minio_client)  # MinIO disabled
):
    template_content = await template_file.read()
    mapping_content = await tt_mapping_file.read()

    try:
        validate_template_mapping(template_content, mapping_content)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    normalised_zones = normalise_from_zones(from_zone)
    
    template_hash = generate_sha256(template_content)
    mapping_hash = generate_sha256(mapping_content)

    # MinIO disabled: Skipping bucket and file upload logic
    template_uuid = uuid.uuid4()
    template_path = f"templates/{template_uuid}/template.xlsx"
    mapping_path = f"templates/{template_uuid}/tt_mapping.xlsx"

    template_data = {
        "lss_id": lss_id,
        "counter_party": counter_party,
        "from_zones": normalised_zones,
        "direction": direction,
        "email_address": email,
        "billto_biz_unit_id": billto_biz_unit_id,
        "billto_pay_id": billto_pay_id,
        "template_file_path": template_path,
        "tt_mapping_file_path": mapping_path,
        "template_file_hash": template_hash,
        "tt_mapping_file_hash": mapping_hash,
    }

    new_template = await create_template(
        db=db, 
        template_data=template_data, 
        template_name=template_name, 
        email=email
    )

    return {
        "template_id": new_template.uuid,
        "template_name": new_template.template_name,
        "tt_mapping_file_path": new_template.tt_mapping_file_path,
        "email": new_template.email,
        "created_at": new_template.created_at,
        "version": new_template.version,
    }


@router.get("/", response_model=List[TemplateListItem])
async def list_templates(db: AsyncSession = Depends(get_db)):
    """
    Retrieve all active templates.
    """
    templates = await template_service.get_all_active_templates(db)
    return [
        {
            "template_id": t.uuid,
            "template_name": t.template_name,
            "tt_mapping_file_path": t.tt_mapping_file_path,
            "email": t.email,
            "created_at": t.created_at,
            "version": t.version,
        }
        for t in templates
    ]


@router.get("/{template_uuid}", response_model=TemplateResponse)
async def read_template(template_uuid: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """
    # Retrieve a single template by its UUID.
    """
    template = await template_service.get_template_by_uuid(db, template_uuid)
    return template


@router.patch("/{template_uuid}", response_model=TemplateResponse)
async def update_template_endpoint(
    template_uuid: uuid.UUID,
    template_update: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
):
    """

    """
    update_data = template_update.dict(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    updated_template = await template_service.update_template(
        db, template_uuid, update_data
    )
    return updated_template


@router.post("/{template_uuid}/recover", response_model=TemplateUploadResponse)
async def recover_template_endpoint(
    template_uuid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Recover a soft-deleted template within the 30-day recovery window.
    """
    template = await template_service.recover_template(db, template_uuid)
    return {
        "template_id": template.uuid,
        "template_name": template.template_name,
        "tt_mapping_file_path": template.tt_mapping_file_path,
        "email": template.email,
        "created_at": template.created_at,
        "version": template.version,
    }


@router.delete("/{template_uuid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_uuid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    # Soft delete a template.
    """
    await template_service.soft_delete_template(db, template_uuid)
    return
