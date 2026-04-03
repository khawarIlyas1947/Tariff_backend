from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.routers.templates import router as templates_router
from app.routers.vision import router as vision_router
from app.routers.transform import router as transform_router
from app.routers.jobs import router as jobs_router
from app.routers.download import router as download_router
from app.routers.tariff_cards import router as tariff_cards_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Lifespan startup: No scheduled tasks to run in-process.")
    yield
    print("Lifespan shutdown.")

app = FastAPI(
    title="Tariff Management System",
    version="1.0.0",
    lifespan=lifespan
)

origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",")] if settings.CORS_ORIGINS and settings.CORS_ORIGINS != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(templates_router, prefix="/api/v1/templates", tags=["Templates"])
app.include_router(vision_router, prefix="/api/v1/vision", tags=["Vision"])
app.include_router(transform_router, prefix="/api/v1/transform", tags=["Transformation"])
app.include_router(jobs_router, prefix="/api/v1/jobs", tags=["Jobs"])
app.include_router(download_router, prefix="/api/v1", tags=["Download"])
app.include_router(tariff_cards_router, prefix="/api/v1/tariff-cards", tags=["Tariff Cards"])

@app.get("/health")
async def health_check():
    return {"status": "ok"}
