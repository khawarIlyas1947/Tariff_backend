from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
import uuid

class TemplateBase(BaseModel):
    template_name: str
    email: EmailStr

class TemplateCreate(TemplateBase):
    pass

class Template(TemplateBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    template_file_path: Optional[str] = None
    tt_mapping_file_path: Optional[str] = None

    class Config:
        from_attributes = True

class TemplateUploadResponse(BaseModel):
    template_id: uuid.UUID
    template_name: str
    tt_mapping_file_path: str
    email: EmailStr
    created_at: datetime
    version: int

    class Config:
        from_attributes = True

class TemplateListItem(BaseModel):
    template_id: uuid.UUID
    template_name: str
    tt_mapping_file_path: str
    email: EmailStr
    created_at: datetime
    version: int

    class Config:
        from_attributes = True


class TemplateUpdate(BaseModel):
    template_name: Optional[str] = None
    email: Optional[EmailStr] = None
    lss_id: Optional[str] = None
    counter_party: Optional[str] = None
    from_zones: Optional[str] = None
    direction: Optional[str] = None
    email_address: Optional[str] = None
    billto_biz_unit_id: Optional[str] = None
    billto_pay_id: Optional[str] = None
    supported_transport_types: Optional[List[str]] = None

    class Config:
        from_attributes = True


class TemplateResponse(TemplateBase):
    uuid: uuid.UUID
    lss_id: str
    counter_party: str
    from_zones: str
    direction: str
    email_address: Optional[str] = None
    billto_biz_unit_id: Optional[str] = None
    billto_pay_id: Optional[str] = None
    template_file_path: str
    tt_mapping_file_path: str
    created_at: datetime
    updated_at: datetime
    version: int
    is_active: bool
    header_fingerprint: Optional[str] = None
    supported_transport_types: Optional[List[str]] = None
    validation_warnings: Optional[dict] = None

    class Config:
        from_attributes = True
