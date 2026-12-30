from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.recovery_routes import router as recovery_router
from backend.app.api.timeline_routes import router as timeline_router
from backend.app.api.reports_routes import router as reports_router

from backend.app.api.routes import router
from backend.app.core.config import settings
from backend.app.database.session import Base, check_schema, engine
from backend.app.models import forensic_models  # noqa: F401  (importing registers the tables)
from backend.app.services.demo_data import seed_demo_data

STORAGE_FOLDERS = [
    "evidence/original",
    "evidence/forensic_copies",
    "recovered",
    "reports",
]

# The Vite dev server. Browsers treat these two spellings as different origins.
FRONTEND_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup. exist_ok keeps existing folders and their files as they are.
    for folder in STORAGE_FOLDERS:
        Path(settings.storage_dir, folder).mkdir(parents=True, exist_ok=True)

    check_schema()
    Base.metadata.create_all(engine)
    seed_demo_data()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix)
app.include_router(recovery_router, prefix=settings.api_prefix)
app.include_router(timeline_router, prefix=settings.api_prefix)
app.include_router(reports_router, prefix=settings.api_prefix)

# Serve the production React frontend when its build is available.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIST, html=True),
        name="frontend",
    )