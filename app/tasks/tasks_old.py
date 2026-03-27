from app.celery_app import celery_app


@celery_app.task
def cleanup_expired_templates():
    import asyncio
    from app.core.database import AsyncSessionLocal
    from app.utils.cleanup import hard_delete_expired_templates

    async def run():
        async with AsyncSessionLocal() as db:
            deleted = await hard_delete_expired_templates(db)
            print(f"Cleanup: {deleted} expired templates hard deleted")

    asyncio.run(run())
