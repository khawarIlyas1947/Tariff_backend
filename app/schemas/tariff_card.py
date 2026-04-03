from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import Optional
import uuid


class TariffCardSummary(BaseModel):
    uuid: uuid.UUID
    job_id: str
    lss_id: str
    carrier: Optional[str] = None
    output_file_path: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TariffCardUpdate(BaseModel):
    carrier: Optional[str] = None
    output_file_path: Optional[str] = None


class FeedbackCreate(BaseModel):
    feedback_text: str
    system_error_ref: Optional[str] = None


class FeedbackResponse(BaseModel):
    id: int
    tariff_card_id: int
    feedback_text: str
    system_error_ref: Optional[str] = None
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)
