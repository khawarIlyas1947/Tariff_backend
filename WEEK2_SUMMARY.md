# Week 2 Progress Summary
## Tariff Management System — Backend

### Overview
Week 2 work focused on implementing the initial **Template Upload** backend flow, including API endpoints, database operations, MinIO storage integration, and automated cleanup of soft-deleted template records.

---

## Completed (Implemented)

### 1) Templates API (FastAPI Router)
- Implemented `POST /templates/` endpoint to accept `multipart/form-data`.
- Captures template metadata fields:
  - `template_name`, `lss_id`, `counter_party`, `from_zones`, `email`
  - Optional: `bill_to_biz_unit_id`, `bill_to_pay_id`
- Supports file uploads:
  - Required: `tariff_file`
  - Optional: `tt_mapping_file`
- Validates uploaded tariff file extension (allowed: `xlsx`, `xls`, `xlsb`, `pdf`).
- Uploads files to MinIO under path: `<file_uuid>/<filename>`.

File: `app/routers/templates.py`

### 2) Template Service Layer (DB Logic)
- Implemented uniqueness validation against existing **active** templates:
  - Uniqueness key: `lss_id + counter_party + from_zone` (where `is_deleted = False`).
- Implemented creation logic to create one DB record per `from_zone` provided.
- Implemented soft delete:
  - Sets `is_deleted = True`
  - Sets `deleted_at = datetime.utcnow()`

File: `app/services/template_service.py`

### 3) Schemas (Pydantic)
- Added schemas for request/response payload shaping:
  - `TemplateCreateSchema`
  - `TemplateResponseSchema` with `from_attributes = True`

File: `app/schemas/template.py`

### 4) MinIO Client Utility
- Added shared utility for uploading file bytes to MinIO.

File: `app/utils/minio_client.py`

### 5) Cleanup Logic (30-day retention)
- Implemented hard-delete job for templates that were soft-deleted more than 30 days ago.
- A background task is scheduled using FastAPI lifespan to run once every 24 hours.

Files:
- `app/utils/cleanup.py`
- `app/main.py`

### 6) Main Application Wiring
- Updated FastAPI app to:
  - Include templates router
  - Expose `GET /health` endpoint
  - Start background cleanup task during app lifespan

File: `app/main.py`

---

## Pending / Not Implemented Yet

### Strict Template File Validation
The following strict backend validations are **not yet implemented** because the uploaded file content (Excel/PDF) is not being parsed to inspect headers/columns:
- Mandatory column checks (presence of required columns)
- Exact column sequence validation (order enforcement)

### Notes
- PDF uploads are allowed by extension, but strict column validation is not applied to PDFs.

---

## Status
Week 2 — In Progress ✅
Strict template validation logic (mandatory columns + sequence checks) remains pending.
