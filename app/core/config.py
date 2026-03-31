from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str
    MINIO_ENDPOINT: Optional[str] = None
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None
    MINIO_BUCKET_TEMPLATES: Optional[str] = None
    MINIO_BUCKET_RATECARDS: Optional[str] = None
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    CORS_ORIGINS: str = "*"

    class Config:
        env_file = ".env"


settings = Settings()

