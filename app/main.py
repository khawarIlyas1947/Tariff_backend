from fastapi import FastAPI
from contextlib import asynccontextmanager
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

app.include_router(templates_router)
app.include_router(vision_router)
app.include_router(transform_router)
app.include_router(jobs_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
