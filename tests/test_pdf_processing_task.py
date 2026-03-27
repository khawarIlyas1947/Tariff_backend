import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.tasks.ai_tasks import async_perform_ai_transformation
from app.models.base import JobStatus, Template
import uuid

@pytest.mark.asyncio
@patch("app.tasks.ai_tasks.extract_text_with_boxes")
@patch("app.tasks.ai_tasks.get_minio_client")
async def test_pdf_processing_low_confidence(mock_minio, mock_extract, db_session: AsyncMock):
    """
    Tests that the AI task correctly handles a PDF with low OCR confidence.
    """
    # --- Setup Mocks ---
    job_id = str(uuid.uuid4())
    template_uuid = uuid.uuid4()

    # Mock DB Objects
    mock_job = JobStatus(
        job_id=job_id,
        template_id=template_uuid,
        status="PENDING",
        rate_card_path=f"rate_cards/{job_id}/rate_card.pdf",
        requires_user_action=False
    )
    mock_template = Template(uuid=template_uuid, version=1, is_active=True)
    
    db_session.add_all([mock_job, mock_template])
    await db_session.commit()

    # Mock MinIO
    mock_minio_client = MagicMock()
    mock_minio.return_value = mock_minio_client
    # Create a mock for the response object that get_object returns
    mock_response = MagicMock()
    mock_response.read.return_value = b"fake pdf content"
    mock_minio_client.get_object.return_value = mock_response


    # Mock PDF Processor
    mock_extract.return_value = [
        {'text': 'word1', 'conf': 50, 'left': 10, 'top': 10, 'width': 50, 'height': 10},
        {'text': 'word2', 'conf': 60, 'left': 70, 'top': 10, 'width': 50, 'height': 10},
    ]

    # --- Run Task ---
    # We need to patch 'get_db' within the task's module scope
    with patch("app.tasks.ai_tasks.get_db", return_value=db_session):
         # Re-patch anext for this specific async context
        with patch('app.tasks.ai_tasks.anext', new_callable=AsyncMock) as mock_anext:
            mock_anext.return_value = db_session
            await async_perform_ai_transformation(job_id)


    # --- Assertions ---
    await db_session.refresh(mock_job)

    # Verify MinIO was called
    mock_minio_client.get_object.assert_called_once_with("tariff-management", mock_job.rate_card_path)

    # Verify PDF extraction was called
    mock_extract.assert_called_once()

    # Verify job status is updated to PENDING_REVIEW
    assert mock_job.status == 'PENDING_REVIEW'
    assert mock_job.requires_user_action is True
    assert "extraction_metadata" in mock_job.result_details
    assert mock_job.result_details["extraction_metadata"]["avg_confidence"] == 55.0
