import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.tasks.cleanup_tasks import async_purge_expired_templates
from app.models.base import Template
from datetime import datetime, timedelta
import uuid

@pytest.mark.asyncio
@patch("app.tasks.cleanup_tasks.get_minio_client")
async def test_purge_expired_templates(mock_minio, db_session: AsyncMock):
    """
    Tests that the cleanup task correctly identifies and deletes expired,
    inactive templates and their associated files from MinIO.
    """
    # --- Setup Mocks ---

    # Create mock templates
    template_to_delete = Template(
        id=1,
        uuid=uuid.uuid4(),
        is_active=False,
        updated_at=datetime.utcnow() - timedelta(days=45),
        template_file_path="path/to/delete_me.xlsx",
        tt_mapping_file_path="path/to/delete_me_mapping.xlsx"
    )
    template_to_keep_active = Template(
        id=2,
        uuid=uuid.uuid4(),
        is_active=True, # Should not be deleted
        updated_at=datetime.utcnow() - timedelta(days=45)
    )
    template_to_keep_recent = Template(
        id=3,
        uuid=uuid.uuid4(),
        is_active=False,
        updated_at=datetime.utcnow() - timedelta(days=15) # Should not be deleted
    )

    db_session.add_all([template_to_delete, template_to_keep_active, template_to_keep_recent])
    await db_session.commit()

    # Mock MinIO
    mock_minio_client = MagicMock()
    mock_minio.return_value = mock_minio_client

    # --- Run Task ---
    with patch("app.tasks.cleanup_tasks.get_db", return_value=db_session):
        with patch('app.tasks.cleanup_tasks.anext', new_callable=AsyncMock) as mock_anext:
            mock_anext.return_value = db_session
            await async_purge_expired_templates()

    # --- Assertions ---

    # Verify MinIO remove_object was called for the correct files
    assert mock_minio_client.remove_object.call_count == 2
    mock_minio_client.remove_object.assert_any_call("tariff-management", template_to_delete.template_file_path)
    mock_minio_client.remove_object.assert_any_call("tariff-management", template_to_delete.tt_mapping_file_path)

    # Verify the template was deleted from the DB
    deleted_template = await db_session.get(Template, 1)
    assert deleted_template is None

    # Verify other templates still exist
    kept_template_active = await db_session.get(Template, 2)
    assert kept_template_active is not None
    kept_template_recent = await db_session.get(Template, 3)
    assert kept_template_recent is not None
