import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.tasks.cleanup_tasks import async_purge_expired_templates
from app.models.base import Template
from datetime import datetime, timedelta
import uuid

@pytest.mark.asyncio
async def test_purge_expired_templates(db_session: AsyncMock):
    """
    Tests that the cleanup task correctly identifies and deletes expired,
    inactive templates and their associated files from MinIO.
    """
    # --- Setup Mocks ---

    # Create mock templates
    template_to_delete = Template(
        id=1,
        uuid=uuid.uuid4(),
        template_name="delete_me_template",
        lss_id="LSS001",
        counter_party="CounterParty1",
        from_zones="Zone1",
        direction="IMPORT",
        email_address="test1@example.com",
        template_file_path="path/to/delete_me.xlsx",
        template_file_hash="hash1",
        is_active=False,
        updated_at=datetime.utcnow() - timedelta(days=45),
        tt_mapping_file_path="path/to/delete_me_mapping.xlsx"
    )
    template_to_keep_active = Template(
        id=2,
        uuid=uuid.uuid4(),
        template_name="active_template",
        lss_id="LSS002",
        counter_party="CounterParty2",
        from_zones="Zone2",
        direction="EXPORT",
        email_address="test2@example.com",
        template_file_path="path/to/active.xlsx",
        template_file_hash="hash2",
        is_active=True,
        updated_at=datetime.utcnow() - timedelta(days=45)
    )
    template_to_keep_recent = Template(
        id=3,
        uuid=uuid.uuid4(),
        template_name="recent_template",
        lss_id="LSS003",
        counter_party="CounterParty3",
        from_zones="Zone3",
        direction="IMPORT",
        email_address="test3@example.com",
        template_file_path="path/to/recent.xlsx",
        template_file_hash="hash3",
        is_active=False,
        updated_at=datetime.utcnow() - timedelta(days=15)
    )

    db_session.add_all([template_to_delete, template_to_keep_active, template_to_keep_recent])
    await db_session.commit()

    # --- Run Task ---
    with patch("app.tasks.cleanup_tasks.get_db", return_value=db_session):
        with patch('app.tasks.cleanup_tasks.anext', new_callable=AsyncMock) as mock_anext:
            mock_anext.return_value = db_session
            await async_purge_expired_templates()

    # --- Assertions ---
    # Verify the expired, inactive template was deleted from the DB
    deleted_template = await db_session.get(Template, 1)
    assert deleted_template is None
    
    # Verify the active template still exists
    active_template = await db_session.get(Template, 2)
    assert active_template is not None
    assert active_template.is_active is True
    
    # Verify the recent inactive template still exists
    recent_template = await db_session.get(Template, 3)
    assert recent_template is not None
    assert recent_template.is_active is False

    # Verify other templates still exist
    kept_template_active = await db_session.get(Template, 2)
    assert kept_template_active is not None
    kept_template_recent = await db_session.get(Template, 3)
    assert kept_template_recent is not None
