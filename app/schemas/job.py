from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, model_validator
from fastapi import UploadFile
from typing import Optional, Literal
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
    status: str = "queued"
    template_id: uuid.UUID
    template_match_status: str
    message: str = "Processing started"

class TransformPrecheckResponse(BaseModel):
    job_id: str
    precheck_status: str  # "valid", "warning", "error"
    confidence: float  # 0-1
    message: str
    details: Optional[dict] = None
    
    model_config = ConfigDict(from_attributes=True)

class JobSchemaActionRequest(BaseModel):
    action: Literal["approve", "select", "cancel"]
    schema_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_schema_id_for_select(self):
        action = self.action
        schema_id = self.schema_id
        if action == "select" and not schema_id:
            raise ValueError("schema_id is required when action is 'select'")
        return self


class JobStatusUpdate(BaseModel):
    status: Optional[str] = None
    requires_user_action: Optional[bool] = None
    error_message: Optional[str] = None
    result_details: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class JobStatusResponse(BaseModel):
    job_id: str
    template_id: Optional[uuid.UUID] = None
    status: str
    requires_user_action: bool
    confidence_score: Optional[float] = None
    suggested_schema_id: Optional[str] = None
    master_data: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
