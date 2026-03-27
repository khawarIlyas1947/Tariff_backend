# Tariff Management System - Backend

A robust FastAPI backend for managing tariff templates and processing rate cards, featuring a versioned database, asynchronous task processing, and automated data handling.

## Core Features

- **Template Versioning**: Uploading a template with the same unique identifiers (`lss_id`, `from_zones`, `direction`) as an existing one will create a new, active version and deactivate the old one. This provides a complete history of changes.
- **Cross-Validation**: Before a template is accepted, the system cross-validates the uploaded template and its mapping file to ensure sheet names correspond, preventing data integrity issues.
- **Asynchronous Transformation**: Rate card processing is handled in the background by Celery workers, ensuring the API remains responsive.
- **PDF Processing with OCR**: The system can process PDF rate cards, using Tesseract OCR to extract text and bounding box information. It calculates an average confidence score and flags jobs for manual review if the quality is low.
- **Automated Cleanup**: A daily scheduled task automatically purges soft-deleted templates older than 30 days, keeping the database clean.
- **Object Storage**: All template and rate card files are securely stored in a MinIO object storage server.

## Architecture

- **Framework**: FastAPI (Async)
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy 2.0 (Async)
- **Migrations**: Alembic
- **Task Queue**: Celery with a Redis broker
- **Object Storage**: MinIO

## API Endpoints

- `POST /templates/`: Upload a new template. If a template with the same unique identifiers exists, it will be versioned.
- `POST /transform/`: Submit a rate card for processing. Can be linked to a specific template version (`template_id`) or the system will find the best match.

## Getting Started

### Prerequisites
- Python 3.12+
- Docker & Docker Compose
- Redis (`sudo apt-get install redis-server`)

### Setup Instructions

1.  **Clone & Navigate**:
    ```bash
    # git clone ...
    cd tariff_backend
    ```

2.  **Create Virtual Environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Setup Environment Variables**:
    The application uses Pydantic settings. Configuration is loaded from environment variables. You can create a `.env` file to manage them.

5.  **Start Docker Services (PostgreSQL + MinIO)**:
    ```bash
    docker-compose up -d
    ```

6.  **Run Database Migrations**:
    Ensure your database URL is correctly set in your environment.
    ```bash
    alembic upgrade head
    ```

7.  **Run the FastAPI Server**:
    ```bash
    uvicorn app.main:app --reload
    ```

8.  **Start the Celery Worker**:
    In a new terminal, start the Celery worker to process background tasks.
    ```bash
    celery -A app.celery_app.celery_app worker --loglevel=info
    ```

9.  **Start the Celery Beat Scheduler**:
    In another terminal, start the Celery beat scheduler for periodic tasks (like cleanup).
    ```bash
    celery -A app.celery_app.celery_app beat --loglevel=info
    ```

## Verifying the Setup

- **MinIO Dashboard**: [http://localhost:9001](http://localhost:9001) (Credentials are in `docker-compose.yml`)
- **PostgreSQL**: Running on `localhost:5432`
- **API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

