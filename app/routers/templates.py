from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
"""MinIO integration disabled for local/dev environment."""
import uuid
import io
import os
import re
from typing import List, Optional
import pandas as pd

from app.core.database import get_db
from app.models.base import Template
from app.schemas.template import TemplateUploadResponse, TemplateCreate, TemplateUpdate, TemplateResponse, TemplateListItem, TTMappingResponse
from app.services import template_service
from app.services.template_service import create_template, update_template, soft_delete_template, find_overlapping_active_templates
from app.services.audit_service import log_audit
from app.services.validation import (
    validate_template_mapping,
    validate_template_metadata,
    extract_template_metadata_from_excel,
    normalise_from_zones,
    generate_sha256,
)
# MinIO import removed

def validate_xlsx_only(file: UploadFile, field_name: str) -> None:
    """Validate that uploaded file is XLSX format only."""
    if file is None:
        return
    filename = (file.filename or "").lower()
    if not filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} must be XLSX format only. "
                   f"Other formats (XLS, XLSB, PDF) are not accepted. "
                   f"Received: {file.filename}"
        )

router = APIRouter(tags=["Templates"])

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TemplateUploadResponse)
async def upload_template(
    template_name: str = Form(...),
    email_address: EmailStr = Form(...),
    lss_id: str = Form(...),
    counter_party: str = Form(...),
    from_zone: str = Form(...),
    direction: str = Form("outbound"),
    billto_biz_unit_id: str = Form(None),
    billto_pay_id: str = Form(None),
    overwrite_confirmed: bool = Form(False),
    template_file: UploadFile = File(...),
    tt_mapping_file: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    # minio_client: Minio = Depends(get_minio_client)  # MinIO disabled
):
    # GROUP 1: Validate required popup fields from Super User
    if not lss_id or not isinstance(lss_id, str) or not lss_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'lss_id' is missing or empty."
        )
    
    if not counter_party or not isinstance(counter_party, str) or not counter_party.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'counter_party' is missing or empty."
        )
    
    if len(counter_party.strip()) > 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'counter_party' must not exceed 5 characters (FRD rule)."
        )
    
    if not billto_biz_unit_id or not isinstance(billto_biz_unit_id, str) or not billto_biz_unit_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'billto_biz_unit_id' is missing or empty."
        )
    
    if not billto_pay_id or not isinstance(billto_pay_id, str) or not billto_pay_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'billto_pay_id' is missing or empty."
        )
    
    if not from_zone or not isinstance(from_zone, str) or not from_zone.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required field 'from_zone' is missing or empty."
        )
    
    validate_xlsx_only(template_file, "Tariff Template file")
    if tt_mapping_file is not None:
        validate_xlsx_only(tt_mapping_file, "TT Mapping file")
    
    template_content = await template_file.read()
    mapping_content = None
    mapping_hash = None
    mapping_path = None
    
    if tt_mapping_file is not None:
        mapping_content = await tt_mapping_file.read()

    normalised_zones = normalise_from_zones(from_zone)
    existing_templates = await find_overlapping_active_templates(db, lss_id, normalised_zones, direction)
    if existing_templates and not overwrite_confirmed:
        existing_template = existing_templates[0]
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "detail": "DUPLICATE_TEMPLATE",
                "message": "A tariff template already exists for the selected LSS ID and From Zone. Uploading a new template will overwrite the existing version. Do you want to continue?",
                "existing_template_id": str(existing_template.uuid),
            },
        )

    try:
        if mapping_content is not None:
            validate_template_mapping(template_content, mapping_content)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    template_hash = generate_sha256(template_content)
    if mapping_content is not None:
        mapping_hash = generate_sha256(mapping_content)

    # MinIO disabled: Skipping bucket and file upload logic
    template_uuid = uuid.uuid4()
    template_path = f"templates/{template_uuid}/template.xlsx"
    if mapping_content is not None:
        mapping_path = f"templates/{template_uuid}/tt_mapping.xlsx"

    template_data = {
        "lss_id": lss_id,
        "counter_party": counter_party,
        "from_zones": normalised_zones,
        "direction": direction,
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
        email_address=email_address
    )

    warnings: List[str] = []
    metadata_from_ui = {
        "lss_id": lss_id,
        "counter_party": counter_party,
        "from_zone": from_zone,
        "email_address": email_address,
        "billto_biz_unit_id": billto_biz_unit_id,
        "billto_pay_id": billto_pay_id,
    }

    try:
        metadata_from_excel = extract_template_metadata_from_excel(template_content)
    except Exception:
        metadata_from_excel = {}

    warnings = validate_template_metadata(
        metadata_from_ui,
        metadata_from_excel,
    )

    # Log audit trail for template creation
    await log_audit(
        db=db,
        action="CREATE",
        performed_by=str(email_address),
        entity_type="template",
        entity_id=new_template.id
    )

    return {
        "template_id": new_template.uuid,
        "template_name": new_template.template_name,
        "tt_mapping_file_path": new_template.tt_mapping_file_path,
        "email_address": new_template.email_address,
        "created_at": new_template.created_at,
        "version": new_template.version,
        "warnings": warnings,
    }

    # Note: Audit logging is attempted in background after response
    # This is a fire-and-forget to not block the response
    await log_audit(
        db=db,
        action="CREATE",
        performed_by=str(email_address),
        entity_type="template",
        entity_id=new_template.id
    )

    return {
        "template_id": new_template.uuid,
        "template_name": new_template.template_name,
        "tt_mapping_file_path": new_template.tt_mapping_file_path,
        "email_address": new_template.email_address,
        "created_at": new_template.created_at,
        "version": new_template.version,
        "warnings": warnings,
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
            "template_file_path": t.template_file_path,
            "email_address": t.email_address,
            "created_at": t.created_at,
            "version": t.version,
        }
        for t in templates
    ]


@router.get("/{template_id}", response_model=TemplateResponse)
async def read_template(template_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """
    # Retrieve a single template by its UUID.
    """
    template = await template_service.get_template_by_uuid(db, template_id)
    return {
        "template_id": template.uuid,
        "template_name": template.template_name,
        "lss_id": template.lss_id,
        "counter_party": template.counter_party,
        "from_zones": template.from_zones,
        "direction": template.direction,
        "email_address": template.email_address,
        "billto_biz_unit_id": template.billto_biz_unit_id,
        "billto_pay_id": template.billto_pay_id,
        "template_file_path": template.template_file_path,
        "tt_mapping_file_path": template.tt_mapping_file_path,
        "created_at": template.created_at,
        "updated_at": template.updated_at,
        "version": template.version,
        "is_active": template.is_active,
        "header_fingerprint": template.header_fingerprint,
        "supported_transport_types": template.supported_transport_types,
        "validation_warnings": template.validation_warnings,
    }


@router.patch("/{template_id}", response_model=TemplateResponse)
async def update_template_endpoint(
    template_id: uuid.UUID,
    template_update: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
):
    """

    """
    update_data = template_update.dict(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    updated_template = await template_service.update_template(
        db, template_id, update_data
    )
    return {
        "template_id": updated_template.uuid,
        "template_name": updated_template.template_name,
        "lss_id": updated_template.lss_id,
        "counter_party": updated_template.counter_party,
        "from_zones": updated_template.from_zones,
        "direction": updated_template.direction,
        "email_address": updated_template.email_address,
        "billto_biz_unit_id": updated_template.billto_biz_unit_id,
        "billto_pay_id": updated_template.billto_pay_id,
        "template_file_path": updated_template.template_file_path,
        "tt_mapping_file_path": updated_template.tt_mapping_file_path,
        "created_at": updated_template.created_at,
        "updated_at": updated_template.updated_at,
        "version": updated_template.version,
        "is_active": updated_template.is_active,
        "header_fingerprint": updated_template.header_fingerprint,
        "supported_transport_types": updated_template.supported_transport_types,
        "validation_warnings": updated_template.validation_warnings,
    }


@router.post("/{template_id}/recover", response_model=TemplateUploadResponse)
async def recover_template_endpoint(
    template_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Recover a soft-deleted template within the 30-day recovery window.
    """
    template = await template_service.recover_template(db, template_id)
    return {
        "template_id": template.uuid,
        "template_name": template.template_name,
        "tt_mapping_file_path": template.tt_mapping_file_path,
        "email_address": template.email_address,
        "created_at": template.created_at,
        "version": template.version,
    }


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    # Soft delete a template.
    """
    template = await template_service.get_template_by_uuid(db, template_id)
    await template_service.soft_delete_template(db, template_id)
    await log_audit(
        db=db,
        action="DELETE",
        performed_by="system",
        entity_type="template",
        entity_id=template.id
    )
    return


@router.get("/{template_id}/tt-mapping", response_model=TTMappingResponse)
async def get_tt_mapping(
    template_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Return TT mapping rows for frontend editing."""
    template = await template_service.get_template_by_uuid(db, template_id)
    mapping_path = template.tt_mapping_file_path

    if not mapping_path or not os.path.exists(mapping_path):
        raise HTTPException(status_code=404, detail="TT mapping file not found")

    try:
        df = pd.read_excel(mapping_path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Failed to parse TT mapping file: {exc}")

    normalized_columns = {re.sub(r"\s+", " ", str(col).strip()).lower(): col for col in df.columns}

    def get_col(*candidates: str):
        for candidate in candidates:
            key = re.sub(r"\s+", " ", candidate.strip()).lower()
            if key in normalized_columns:
                return normalized_columns[key]
        return None

    transport_col = get_col("Transport Type")
    description_col = get_col("Description")
    lcc_col = get_col("LCC")
    sub_lcc_col = get_col("Sub-LCC", "Sub LCC")
    rate_card_sheet_col = get_col("Rate Card Sheet")

    required = [transport_col, description_col, lcc_col, rate_card_sheet_col]
    if any(column is None for column in required):
        raise HTTPException(status_code=422, detail="TT mapping file is missing required columns")

    rows = []
    for _, record in df.iterrows():
        transport_type = "" if pd.isna(record.get(transport_col)) else str(record.get(transport_col)).strip()
        description = "" if pd.isna(record.get(description_col)) else str(record.get(description_col)).strip()
        lcc_raw = "" if pd.isna(record.get(lcc_col)) else str(record.get(lcc_col)).strip()
        rate_card_sheet = "" if pd.isna(record.get(rate_card_sheet_col)) else str(record.get(rate_card_sheet_col)).strip()

        if sub_lcc_col:
            sub_lcc_value = "" if pd.isna(record.get(sub_lcc_col)) else str(record.get(sub_lcc_col)).strip()
            lcc_value = lcc_raw
        else:
            parts = [part for part in re.split(r"\s+", lcc_raw) if part]
            lcc_value = parts[0] if len(parts) > 0 else ""
            sub_lcc_value = parts[1] if len(parts) > 1 else ""

        rows.append(
            {
                "transport_type": transport_type,
                "description": description,
                "lcc": lcc_value,
                "sub_lcc": sub_lcc_value,
                "rate_card_sheet": rate_card_sheet,
            }
        )

    return {
        "template_id": template.uuid,
        "rows": rows,
    }
