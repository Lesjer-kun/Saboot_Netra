
from fastapi import APIRouter, Depends, HTTPException

from backend.app.timeline.service import build_timeline_response


router = APIRouter(tags=["timeline"])


def get_timeline_db():
    """Load the database dependency when the endpoint is called."""
    try:
        from backend.app.database.session import get_db
    except ImportError as exc:
        raise RuntimeError(
            "Timeline API requires the integrated database module."
        ) from exc

    yield from get_db()


def _load_case_model():
    """Load the actual Case model after database integration."""
    try:
        from backend.app.models.forensic_models import Case
    except ImportError as exc:
        raise RuntimeError(
            "Timeline API requires the integrated Case model."
        ) from exc

    return Case


@router.get(
    "/cases/{case_id}/timeline",
    summary="Get a case's camera timeline",
)
def get_case_timeline(
    case_id: int,
    db=Depends(get_timeline_db),
):
    """Return the cameras and fixed events for a case."""
    Case = _load_case_model()

    case = db.get(Case, case_id)

    if case is None:
        raise HTTPException(
            status_code=404,
            detail=f"Case {case_id} was not found.",
        )

    return build_timeline_response(case.cameras)
