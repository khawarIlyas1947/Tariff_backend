from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List
from datetime import datetime
import uuid

class TemplateBase(BaseModel):
    template_name: str
    email_address: EmailStr

class TemplateCreate(TemplateBase):
    pass

class Template(TemplateBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    template_file_path: Optional[str] = None
    tt_mapping_file_path: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class TemplateUploadResponse(BaseModel):
    template_id: uuid.UUID
    template_name: str
    tt_mapping_file_path: Optional[str] = None
    email_address: EmailStr
    created_at: datetime
    version: int
    warnings: Optional[List[str]] = []

    model_config = ConfigDict(from_attributes=True)

class TemplateListItem(BaseModel):
    template_id: uuid.UUID
    template_name: str
    tt_mapping_file_path: Optional[str] = None
    template_file_path: Optional[str] = None
    email_address: EmailStr
    created_at: datetime
    version: int

    model_config = ConfigDict(from_attributes=True)


class TemplateUpdate(BaseModel):
    template_name: Optional[str] = None
    email_address: Optional[EmailStr] = None
    lss_id: Optional[str] = None
    counter_party: Optional[str] = None
    from_zones: Optional[str] = None
    direction: Optional[str] = None
    billto_biz_unit_id: Optional[str] = None
    billto_pay_id: Optional[str] = None
    supported_transport_types: Optional[List[str]] = None

    model_config = ConfigDict(from_attributes=True)


class TemplateResponse(BaseModel):
    template_id: uuid.UUID
    template_name: str
    lss_id: str
    counter_party: str
    from_zones: str
    direction: str
    email_address: Optional[str] = None
    billto_biz_unit_id: Optional[str] = None
    billto_pay_id: Optional[str] = None
    template_file_path: str
    tt_mapping_file_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    version: int
    is_active: bool
    header_fingerprint: Optional[str] = None
    supported_transport_types: Optional[List[str]] = None
    validation_warnings: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class TTMappingRow(BaseModel):
    transport_type: str
    description: str
    lcc: str
    sub_lcc: str
    rate_card_sheet: str


class TTMappingResponse(BaseModel):
    template_id: uuid.UUID
    rows: list[TTMappingRow]
