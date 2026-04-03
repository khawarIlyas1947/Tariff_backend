"""Audit trail service for tracking system actions."""
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base import AuditTrail
from datetime import datetime


async def log_audit(
    db: AsyncSession,
    action: str,
    performed_by: str,
    entity_type: str,
    entity_id: int,
    ip_address: str = None,
    extra_metadata: dict = None
) -> None:
    """
    Log an audit trail entry for system actions.
    
    Never blocks main flow if audit logging fails.
    
    Args:
        db: Database session
        action: Action type (CREATE, UPDATE, DELETE, TRANSFORM, FEEDBACK)
        performed_by: User email or system identifier
        entity_type: Type of entity (template, job, tariff_card, feedback)
        entity_id: ID of the entity
        ip_address: Optional client IP address
        extra_metadata: Optional additional metadata as dict
    """
    try:
        record = AuditTrail(
            action=action,
            performed_by=performed_by,
            entity_type=entity_type,
            entity_id=entity_id,
            timestamp=datetime.utcnow(),
            ip_address=ip_address,
            extra_metadata=extra_metadata or {}
        )
        db.add(record)
        await db.commit()
    except Exception:
        # Never crash main flow due to audit failure
        # Audit logging is best-effort only
        pass
