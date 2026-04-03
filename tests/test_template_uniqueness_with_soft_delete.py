import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.template_service import create_template

@pytest.mark.asyncio
async def test_template_uniqueness_and_versioning(db_session: AsyncSession):
    """
    Tests that creating a template with the same unique fields fails,
    but succeeds if the original is soft-deleted, incrementing the version.
    """
    lss_id = "LSS001"
    from_zones = "ZoneA,ZoneB"
    direction = "IMPORT"
    
    template_data = {
        "lss_id": lss_id,
        "counter_party": "TestCounterParty",
        "from_zones": from_zones,
        "direction": direction,
        "template_file_path": "/path/to/template1.xlsx",
        "tt_mapping_file_path": "/path/to/mapping1.xlsx",
        "template_file_hash": "hash1",
        "tt_mapping_file_hash": "hash_mapping1"
    }

    # 1. Create the first template
    new_template_1 = await create_template(
        db_session,
        template_data,
        template_name="Test Template",
        email_address="test@example.com"
    )
    assert new_template_1.lss_id == lss_id
    assert new_template_1.version == 1
    assert new_template_1.is_active is True

    # 2. Attempt to create the exact same template again (should fail due to unique constraint)
    # The service function raises a generic exception, which is not ideal, but we test for it.
    with pytest.raises(Exception):
        await create_template(db_session, template_data)

    # 3. Soft-delete the first template by creating a new version
    template_data_v2 = template_data.copy()
    template_data_v2["template_file_path"] = "/path/to/template2.xlsx"
    template_data_v2["template_file_hash"] = "hash2"

    new_template_2 = await create_template(
        db_session,
        template_data_v2,
        template_name="Test Template",
        email_address="test@example.com"
    )
    assert new_template_2.lss_id == lss_id
    assert new_template_2.version == 2
    assert new_template_2.is_active is True

    # Verify the old template is now inactive
    await db_session.refresh(new_template_1)
    assert new_template_1.is_active is False
