import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.models.base import Template, JobStatus
from sqlalchemy.future import select
import uuid

@pytest.mark.asyncio
@patch("app.routers.transform.perform_ai_transformation.delay")
async def test_transform_endpoint_with_template_id(mock_celery_task, client: TestClient, db_session):
    """
    Tests the /transform/ endpoint when a specific template_id is provided.
    """
    # Setup database with a template
    template_uuid = uuid.uuid4()
    test_template = Template(
        uuid=template_uuid,
        template_name="test_template_001",
        lss_id="LSS002",
        counter_party="TestParty",
        from_zones="ZoneC",
        direction="EXPORT",
        email_address="test@example.com",
        version=1,
        is_active=True,
        template_file_path="path/to/file.xlsx",
        tt_mapping_file_path="path/to/mapping.xlsx",
        template_file_hash="hash_template",
        tt_mapping_file_hash="hash_mapping"
    )
    db_session.add(test_template)
    await db_session.commit()

    # Prepare request
    file_content = b"dummy excel content"
    files = {"rate_card_file": ("test_rate_card.xlsx", file_content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    data = {
        "lss_id": "LSS002",
        "counter_party": "TestParty",
        "from_zone": "ZoneC",
        "billto_biz_unit_id": "BTU001",
        "billto_pay_id": "BPY001",
        "direction": "EXPORT",
        "transport_type": "TRUCK",
        "email_address": "test@example.com",
        "template_id": str(template_uuid),
        "biz_type": "EX",
        "service_id": "SVC001"
    }

    # Make request
    response = client.post("/api/v1/transform/", files=files, data=data)

    # Assertions
    assert response.status_code == 202
    response_data = response.json()
    assert "job_id" in response_data
    assert response_data["status"] == "queued"
    
    # Verify Celery task was called
    mock_celery_task.assert_called_once()
    
    # Verify JobStatus was created in DB
    job_status_result = await db_session.execute(select(JobStatus).where(JobStatus.job_id == response_data["job_id"]))
    job_status = job_status_result.scalars().first()
    assert job_status is not None
    assert job_status.template_id == template_uuid
    assert job_status.status == "QUEUED"
