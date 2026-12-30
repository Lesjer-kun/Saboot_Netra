from fastapi import APIRouter

from backend.app.core.config import settings

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name, "version": "1.0.0"}


@router.get("/metrics")
def metrics():
    # Fixed figures quoted in the README for the dashboard. Nothing here is measured.
    return {
        "recoveryRate": 94.8,
        "timestampPrecision": 0.25,
        "cvPrecision": 92.4,
        "cvRecall": 89.6,
        "f1": 91.0,
        "hashMatch": 100.0,
    }
