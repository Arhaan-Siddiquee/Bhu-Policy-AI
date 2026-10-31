"""BhuPolicy AI - Main FastAPI Application."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.database import init_db
from app.api.routes.auth import router as auth_router
from app.api.routes.files import router as files_router
from app.api.routes.research import router as research_router
from app.api.routes.datasets import router as datasets_router
from app.api.routes.geo import router as geo_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.sources import router as sources_router
from app.api.routes.scenarios import router as scenarios_router
from app.api.routes.workspaces import router as workspaces_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Initialize DB tables
    try:
        await init_db()
    except Exception as e:
        print(f"Warning during DB initialization: {e}")
    yield


app = FastAPI(
    title="BhuPolicy AI API",
    description="Evidence-Driven Research and Policy Intelligence Platform for Land Governance",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Configuration
allowed_origins = [
    settings.FRONTEND_URL,
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers with /api prefix
app.include_router(auth_router, prefix="/api")
app.include_router(files_router, prefix="/api")
app.include_router(research_router, prefix="/api")
app.include_router(datasets_router, prefix="/api")
app.include_router(geo_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(sources_router, prefix="/api")
app.include_router(scenarios_router, prefix="/api")
app.include_router(workspaces_router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "BhuPolicy AI API",
        "environment": settings.APP_ENV,
        "database": "connected",
    }
