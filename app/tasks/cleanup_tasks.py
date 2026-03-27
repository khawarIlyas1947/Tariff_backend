import asyncio
from datetime import datetime, timedelta
from app.celery_app import celery_app
from app.core.database import get_db
from app.models.base import Template
"""MinIO integration disabled for local/dev environment."""
from sqlalchemy import select, delete

@celery_app.task
def purge_expired_templates():
    """
    Permanently deletes soft-deleted templates that are older than 30 days.
    """
    asyncio.run(async_purge_expired_templates())

async def async_purge_expired_templates():
    db_session_gen = get_db()
    db = await anext(db_session_gen)
    # minio_client = get_minio_client()  # MinIO disabled
    
    try:
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # Find expired templates
        expired_templates_stmt = select(Template).where(
            Template.is_active == False,
            Template.updated_at < thirty_days_ago
        )
        result = await db.execute(expired_templates_stmt)
        templates_to_delete = result.scalars().all()

        if not templates_to_delete:
            print("No expired templates to purge.")
            return

        template_ids_to_delete = []
        for template in templates_to_delete:
            try:
                # MinIO disabled: Skipping file deletion
                template_ids_to_delete.append(template.id)
            except Exception as e:
                print(f"Error deleting files for template {template.uuid} from MinIO: {e}")

        # Delete templates from database
        if template_ids_to_delete:
            delete_stmt = delete(Template).where(Template.id.in_(template_ids_to_delete))
            await db.execute(delete_stmt)
            await db.commit()
            print(f"Purged {len(template_ids_to_delete)} expired templates.")

    except Exception as e:
        print(f"An error occurred during template purging: {e}")
        await db.rollback()
    finally:
        if db:
            await db.close()
