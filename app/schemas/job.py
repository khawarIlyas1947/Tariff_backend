from pydantic import BaseModel, EmailStr
from fastapi import UploadFile
from typing import Optional
import uuid

class TransformRequest(BaseModel):
    lss_id: str
    counter_party: str
    from_zone: str
    billto_biz_unit_id: str
    billto_pay_id: str
    direction: str
    transport_type: str
    email_address: EmailStr
    template_id: Optional[uuid.UUID] = None

class TransformResponse(BaseModel):
    job_id: str
    template_id: uuid.UUID

class JobStatusUpdate(BaseModel):
    status: Optional[str] = None
    requires_user_action: Optional[bool] = None
    error_message: Optional[str] = None
    result_details: Optional[dict] = None

    class Config:
        from_attributes = True


class JobStatusResponse(BaseModel):
    job_id: str
    template_id: Optional[uuid.UUID]
    user_type: str
    file_uuid: str
    rate_card_path: Optional[str]
    status: str
    requires_user_action: bool
    created_at: str
    updated_at: str
    error_message: Optional[str]
    result_details: Optional[dict]

    class Config:
        from_attributes = True
