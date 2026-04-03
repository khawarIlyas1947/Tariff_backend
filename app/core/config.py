from pydantic_settings import BaseSettings
from pydantic import ConfigDict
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
    FABRIX_BASE_URL: str = ""
    FABRIX_TOKEN: str = ""
    FABRIX_AGENT_ID: str = ""
    FABRIX_KB_ID: str = ""

    model_config = ConfigDict(env_file=".env")


settings = Settings()

