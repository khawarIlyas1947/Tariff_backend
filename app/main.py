from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.routers.templates import router as templates_router
from app.routers.vision import router as vision_router
from app.routers.transform import router as transform_router
from app.routers.jobs import router as jobs_router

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

app.include_router(templates_router)
app.include_router(vision_router)
app.include_router(transform_router)
app.include_router(jobs_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
