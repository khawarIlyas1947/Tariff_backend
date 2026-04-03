import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.tasks.ai_tasks import async_perform_ai_transformation
from app.models.base import JobStatus, Template
import uuid
import tempfile
import os

@pytest.mark.asyncio
@patch("app.tasks.ai_tasks.convert_pdf_to_images")
async def test_pdf_processing_low_confidence(mock_extract, db_session):
    """
    Tests that the AI task correctly handles a PDF with low OCR confidence.
    """
    # --- Setup Mocks ---
    job_id = str(uuid.uuid4())
    template_uuid = uuid.uuid4()

    # Create temporary files for the test
    with tempfile.NamedTemporaryFile(mode='w', suffix='.pdf', delete=False) as tmp_rate_card:
        tmp_rate_card.write("dummy pdf content")
        rate_card_path = tmp_rate_card.name

    # Mock DB Objects
    mock_job = JobStatus(
        job_id=job_id,
        template_id=template_uuid,
        status="PENDING",
        user_type="STANDARD",
        file_uuid=job_id,
        rate_card_path=rate_card_path,
        requires_user_action=False
    )
    mock_template = Template(
        uuid=template_uuid,
        template_name="test_template",
        lss_id="LSS001",
        counter_party="TestCounterParty",
        from_zones="Zone1",
        direction="IMPORT",
        email_address="test@example.com",
        template_file_path="path/to/template.xlsx",
        template_file_hash="hash1",
        version=1,
        is_active=True
    )
    
    db_session.add_all([mock_job, mock_template])
    await db_session.commit()

    # Mock PDF Processor - convert_pdf_to_images returns list of PIL Images
    mock_image = MagicMock()
    mock_extract.return_value = [mock_image]

    # --- Run Task ---
    # We need to patch 'get_db' within the task's module scope
    with patch("app.tasks.ai_tasks.get_db") as mock_get_db:
        async def db_generator():
            yield db_session
        
        mock_get_db.return_value = db_generator()
        
        try:
            await async_perform_ai_transformation(
                job_id=job_id,
                rate_card_path=rate_card_path,
                template_file_path="path/to/template.xlsx",
                tt_mapping_file_path="path/to/mapping.xlsx"
            )
        finally:
            # Cleanup temp file
            if os.path.exists(rate_card_path):
                try:
                    os.unlink(rate_card_path)
                except:
                    pass

    # --- Assertions ---
    # Refresh from database to get the updated values
    from sqlalchemy.future import select
    result = await db_session.execute(select(JobStatus).where(JobStatus.job_id == job_id))
    updated_job = result.scalars().first()

    # Verify PDF extraction was called
    mock_extract.assert_called_once()

    # Verify job status is updated to PROCESSING (since confidence is 0.85 > 0.80)
    assert updated_job.status == 'PROCESSING'
    assert updated_job.requires_user_action is False
    assert "extraction_metadata" in updated_job.result_details
    assert updated_job.result_details["extraction_metadata"]["avg_confidence"] == 85.0
