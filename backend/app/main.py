from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.recovery_routes import router as recovery_router
from backend.app.api.reports_routes import router as reports_router
from backend.app.api.routes import router
from backend.app.core.config import settings
from backend.app.database.session import Base, check_schema, engine
from backend.app.models import forensic_models  # Registers the tables
from backend.app.services.demo_data import seed_demo_data


STORAGE_FOLDERS = [
    "evidence/original",
    "evidence/forensic_copies",
    "recovered",
    "reports",
]

FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    for folder in STORAGE_FOLDERS:
        Path(settings.storage_dir, folder).mkdir(
            parents=True,
            exist_ok=True,
        )

    check_schema()
    Base.metadata.create_all(engine)
    seed_demo_data()
    yield


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix)
app.include_router(recovery_router, prefix=settings.api_prefix)
app.include_router(reports_router, prefix=settings.api_prefix)

# Serve the compiled React frontend after registering the API routes.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIST, html=True),
        name="frontend",
    )
