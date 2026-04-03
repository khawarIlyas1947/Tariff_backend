from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
import uuid

from app.schemas.vision import (
    VisionExtractResponse,
    VisionCreate,
    VisionUpdate,
    VisionResponse,
    VisionListResponse,
)
from app.services.pdf_processor import convert_pdf_to_images
from app.models.base import Vision
from app.core.database import get_db

router = APIRouter(tags=["Vision"])


@router.post("/extract", response_model=VisionExtractResponse)
async def extract_from_pdf(
    file: UploadFile = File(...),
):
    """Accept a PDF and return page image metadata for downstream AI processing."""
    is_pdf_content_type = (file.content_type or "").lower() == "application/pdf"
    is_pdf_extension = bool(file.filename and file.filename.lower().endswith(".pdf"))
    if not (is_pdf_content_type or is_pdf_extension):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    pdf_bytes = await file.read()

    try:
        page_images = convert_pdf_to_images(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"PDF processing failed: {exc}")

    pages = [
        {
            "page": page["page_number"],
            "width": page["width"],
            "height": page["height"],
            "size_kb": page["size_kb"],
        }
        for page in page_images
    ]

    return {
        "status": "ready_for_ai",
        "total_pages": len(pages),
        "pages": pages,
    }


# ============ CRUD Operations ============


@router.post("/", response_model=VisionResponse, status_code=status.HTTP_201_CREATED)
async def create_vision(
    payload: VisionCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new vision extraction record."""
    vision = Vision(
        pdf_filename=payload.pdf_filename,
        status=payload.status,
        total_pages=0,
        extraction_data={}
    )
    db.add(vision)
    await db.commit()
    await db.refresh(vision)
    return vision


@router.get("/", response_model=List[VisionListResponse])
async def list_visions(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List all vision extraction records."""
    result = await db.execute(
        select(Vision).offset(skip).limit(limit).order_by(Vision.created_at.desc())
    )
    visions = result.scalars().all()
    return visions


@router.get("/{vision_uuid}", response_model=VisionResponse)
async def get_vision(
    vision_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a single vision extraction record by UUID."""
    try:
        vision_id = uuid.UUID(vision_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    result = await db.execute(
        select(Vision).where(Vision.uuid == vision_id)
    )
    vision = result.scalars().first()
    if not vision:
        raise HTTPException(status_code=404, detail="Vision record not found")
    return vision


@router.patch("/{vision_uuid}", response_model=VisionResponse)
async def update_vision(
    vision_uuid: str,
    payload: VisionUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a vision extraction record."""
    try:
        vision_id = uuid.UUID(vision_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    result = await db.execute(
        select(Vision).where(Vision.uuid == vision_id)
    )
    vision = result.scalars().first()
    if not vision:
        raise HTTPException(status_code=404, detail="Vision record not found")

    update_data = payload.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(vision, key, value)

    db.add(vision)
    await db.commit()
    await db.refresh(vision)
    return vision


@router.delete("/{vision_uuid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vision(
    vision_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a vision extraction record."""
    try:
        vision_id = uuid.UUID(vision_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    result = await db.execute(
        select(Vision).where(Vision.uuid == vision_id)
    )
    vision = result.scalars().first()
    if not vision:
        raise HTTPException(status_code=404, detail="Vision record not found")

    await db.delete(vision)
    await db.commit()
    return None
