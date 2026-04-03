from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException
from datetime import datetime
import uuid

from app.models.base import Template

async def get_active_template(db: AsyncSession, lss_id: str, from_zones: str, direction: str):
    """
    Retrieves the currently active template for a given set of unique identifiers.
    """
    stmt = select(Template).where(
        and_(
            Template.lss_id == lss_id,
            Template.from_zones == from_zones,
            Template.direction == direction,
            Template.is_active == True
        )
    )
    result = await db.execute(stmt)
    return result.scalars().first()


def _split_zones(zones: str) -> set[str]:
    return {zone.strip() for zone in str(zones or "").split(",") if zone and str(zone).strip()}


async def find_overlapping_active_templates(
    db: AsyncSession,
    lss_id: str,
    from_zones: str,
    direction: str,
):
    """
    Finds active templates for the same LSS ID and direction whose zones overlap with the requested zones.
    """
    stmt = select(Template).where(
        and_(
            Template.lss_id == lss_id,
            Template.direction == direction,
            Template.is_active == True,
            Template.deleted_at.is_(None),
        )
    )
    result = await db.execute(stmt)
    requested_zones = _split_zones(from_zones)
    matching_templates = []
    for template in result.scalars().all():
        existing_zones = _split_zones(template.from_zones)
        if requested_zones.intersection(existing_zones):
            matching_templates.append(template)
    return matching_templates


async def get_latest_version(db: AsyncSession, lss_id: str, from_zones: str, direction: str):
    """
    Gets the latest version number for a given set of unique identifiers.
    """
    stmt = select(Template.version).where(
        and_(
            Template.lss_id == lss_id,
            Template.from_zones == from_zones,
            Template.direction == direction
        )
    ).order_by(Template.version.desc()).limit(1)
    result = await db.execute(stmt)
    latest_version = result.scalars().first()
    return latest_version or 0

async def create_template(db: AsyncSession, template_data: dict, template_name: str, email_address: str):
    """
    Creates a new template, handling versioning and soft-deletion of previous versions.
    """
    lss_id = template_data["lss_id"]
    from_zones = template_data["from_zones"]
    direction = template_data["direction"]

    # Deactivate any overlapping active templates for the same LSS ID and direction.
    existing_active_templates = await find_overlapping_active_templates(db, lss_id, from_zones, direction)
    for existing_active_template in existing_active_templates:
        existing_active_template.is_active = False
        existing_active_template.updated_at = datetime.utcnow()
        db.add(existing_active_template)

    # Get the latest version and increment
    latest_version = await get_latest_version(db, lss_id, from_zones, direction)
    new_version = latest_version + 1

    # Create the new template
    new_template = Template(
        **template_data,
        uuid=uuid.uuid4(),
        template_name=template_name,
        email_address=email_address,
        version=new_version,
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_template)
    await db.commit()
    await db.refresh(new_template)
    
    return new_template


async def get_all_active_templates(db: AsyncSession):
    """
    Retrieves all active (non-deleted) templates.
    """
    stmt = select(Template).where(Template.is_active == True).order_by(Template.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_template_by_uuid(db: AsyncSession, template_uuid: uuid.UUID) -> Template:
    """
    Retrieves a template by its UUID.
    """
    stmt = select(Template).where(Template.uuid == template_uuid)
    result = await db.execute(stmt)
    template = result.scalars().first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


async def update_template(db: AsyncSession, template_uuid: uuid.UUID, update_data: dict) -> Template:
    """
    Updates a template's attributes.
    """
    template = await get_template_by_uuid(db, template_uuid)
    for key, value in update_data.items():
        if value is not None:
            setattr(template, key, value)
    template.updated_at = datetime.utcnow()
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


async def soft_delete_template(
    db: AsyncSession,
    template_uuid: uuid.UUID,
) -> Template:
    result = await db.execute(
        select(Template).where(
            and_(
                Template.uuid == template_uuid,
                Template.is_active == True
            )
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    template.is_active = False
    template.deleted_at = datetime.utcnow()
    
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


async def recover_template(
    db: AsyncSession,
    template_uuid: uuid.UUID,
) -> Template:
    """
    Recovers a soft-deleted template if it is within the 30-day recovery window.
    """
    result = await db.execute(
        select(Template).where(
            and_(
                Template.uuid == template_uuid,
                Template.is_active == False,
                Template.deleted_at.isnot(None)
            )
        )
    )
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="Deleted template not found")

    days_since_deletion = (datetime.utcnow() - template.deleted_at).days
    if days_since_deletion > 30:
        raise HTTPException(status_code=410, detail="Recovery window expired. Template has been archived.")

    # Deactivate any template that took its place (same lss_id + from_zones + direction)
    existing_active = await get_active_template(db, template.lss_id, template.from_zones, template.direction)
    if existing_active:
        existing_active.is_active = False
        existing_active.updated_at = datetime.utcnow()
        db.add(existing_active)

    template.is_active = True
    template.deleted_at = None
    template.updated_at = datetime.utcnow()

    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template
