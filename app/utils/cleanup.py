from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta
from app.models.base import TemplateMetadata


async def hard_delete_expired_templates(db: AsyncSession):
    cutoff_date = datetime.utcnow() - timedelta(days=30)
    
    result = await db.execute(
        select(TemplateMetadata).where(
            and_(
                TemplateMetadata.is_deleted == True,
                TemplateMetadata.deleted_at <= cutoff_date
            )
        )
    )
    expired_templates = result.scalars().all()
    
    for template in expired_templates:
        await db.delete(template)
    
    await db.commit()
    return len(expired_templates)
