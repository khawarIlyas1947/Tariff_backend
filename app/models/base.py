import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, JSON, UniqueConstraint, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base

class Template(Base):
    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)
    template_name = Column(String, nullable=False)
    lss_id = Column(String, nullable=False)
    counter_party = Column(String, nullable=False)
    from_zones = Column(String, nullable=False) # Storing as comma-separated string
    direction = Column(String, nullable=False)
    email_address = Column(String, nullable=False)
    billto_biz_unit_id = Column(String, nullable=True)
    billto_pay_id = Column(String, nullable=True)
    template_file_path = Column(String, nullable=False)
    tt_mapping_file_path = Column(String, nullable=True)
    template_file_hash = Column(String(64), nullable=False)
    tt_mapping_file_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    header_fingerprint = Column(String(64), nullable=True)
    supported_transport_types = Column(JSON, nullable=True, default=list)
    validation_warnings = Column(JSON, nullable=True)

    __table_args__ = (
        UniqueConstraint('lss_id', 'from_zones', 'direction', 'version', name='_lss_zones_direction_version_uc'),
    )

class JobStatus(Base):
    __tablename__ = "job_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String, nullable=False, unique=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.uuid"), nullable=True)
    user_type = Column(String, nullable=False)
    file_uuid = Column(String, nullable=False) # This is the hash
    rate_card_path = Column(String, nullable=False)
    output_file_path = Column(String, nullable=True)
    status = Column(String, nullable=False)
    requires_user_action = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message = Column(String, nullable=True)
    result_details = Column(JSON, nullable=True)

class AuditTrail(Base):
    __tablename__ = "audit_trails"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String, nullable=False)
    performed_by = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)
    entity_id = Column(Integer, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    ip_address = Column(String, nullable=True)
    extra_metadata = Column(JSON, nullable=True)


class TariffCard(Base):
    __tablename__ = "tariff_cards"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)
    job_id = Column(String, ForeignKey("job_status.job_id"), nullable=False)
    lss_id = Column(String, nullable=False)
    carrier = Column(String, nullable=True)
    output_file_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tariff_card_id = Column(Integer, ForeignKey("tariff_cards.id"), nullable=False)
    feedback_text = Column(String, nullable=False)
    system_error_ref = Column(String, nullable=True)
    submitted_at = Column(DateTime, default=datetime.utcnow)


class Vision(Base):
    __tablename__ = "visions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)
    pdf_filename = Column(String, nullable=False)
    status = Column(String, default="ready_for_ai", nullable=False)  # ready_for_ai, processing, completed, failed
    total_pages = Column(Integer, nullable=False)
    extraction_data = Column(JSON, nullable=True)  # Stores page details and metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

