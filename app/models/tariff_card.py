import uuid
from sqlalchemy import Column, String, DateTime, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base

class TariffCard(Base):
    __tablename__ = "tariff_cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lss_id = Column(String, nullable=False)
    counter_party = Column(String, nullable=False)
    from_zone = Column(String, nullable=False)
    billto_biz_unit_id = Column(String, nullable=False)
    billto_pay_id = Column(String, nullable=False)
    direction = Column(String, nullable=False)
    transport_type = Column(String, nullable=False)
    email_address = Column(String, nullable=False)
    rate_card_file_path = Column(String, nullable=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates_metadata.id"), nullable=True)
    template_match_status = Column(String, nullable=False) # exact | partial | not_found
    status = Column(String, default='queued', nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
