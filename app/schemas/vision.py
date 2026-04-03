from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
import uuid


class PageInfo(BaseModel):
    page: int
    width: int
    height: int
    size_kb: float


class VisionExtractResponse(BaseModel):
    status: str
    total_pages: int
    pages: list[PageInfo]


class VisionCreate(BaseModel):
    pdf_filename: str
    status: str = "ready_for_ai"


class VisionUpdate(BaseModel):
    status: Optional[str] = None
    extraction_data: Optional[dict] = None


class VisionResponse(BaseModel):
    id: int
    uuid: uuid.UUID
    pdf_filename: str
    status: str
    total_pages: int
    extraction_data: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VisionListResponse(BaseModel):
    id: int
    uuid: uuid.UUID
    pdf_filename: str
    status: str
    total_pages: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
