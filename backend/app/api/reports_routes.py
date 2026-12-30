
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from backend.app.recovery import carver

from backend.app.reports import report_service


router = APIRouter(tags=["reports"])

RECOVERED_JPEG_PATTERN = re.compile(
    r"jpeg_[0-9]+_[0-9a-f]{64}\.jpg"
)


def get_report_db():
    """
    Load the application's database dependency when the endpoint is used.

    The delayed import allows this module to be tested independently
    before Parts 1 and 2 are integrated into the local branch.
    """
    try:
        from backend.app.database.session import get_db
    except ImportError as exc:
        raise RuntimeError(
            "Report downloads require the integrated database module."
        ) from exc

    yield from get_db()


@router.post(
    "/cases/{case_id}/report",
    response_class=FileResponse,
    summary="Generate and download a forensic case report",
)
def download_case_report(
    case_id: int,
    recovered_jpeg: str | None = None,
    db=Depends(get_report_db),
):
    """
    Generate a Section 65B PDF and optionally include a selected
    recovered JPEG thumbnail.
    """

    recovered_jpeg_path = None

    if recovered_jpeg is not None:
        if not RECOVERED_JPEG_PATTERN.fullmatch(recovered_jpeg):
            raise HTTPException(
                status_code=404,
                detail="Recovered image not found.",
            )

        recovered_root = carver.RECOVERED_DIR.resolve()
        candidate = (recovered_root / recovered_jpeg).resolve()

        if candidate.parent != recovered_root or not candidate.is_file():
            raise HTTPException(
                status_code=404,
                detail="Recovered image not found.",
            )

        recovered_jpeg_path = candidate

    try:
        if recovered_jpeg_path is None:
            pdf_path, pdf_sha256 = report_service.generate_case_report(
                db=db,
                case_id=case_id,
            )
        else:
            pdf_path, pdf_sha256 = report_service.generate_case_report(
                db=db,
                case_id=case_id,
                recovered_jpeg_path=recovered_jpeg_path,
            )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    report_file = Path(pdf_path)

    if not report_file.is_file():
        raise HTTPException(
            status_code=500,
            detail="The generated report file could not be found.",
        )

    if not isinstance(pdf_sha256, str) or not re.fullmatch(
        r"[0-9a-fA-F]{64}", pdf_sha256
    ):
        raise HTTPException(
            status_code=500,
            detail="The generated report has an invalid SHA-256 digest.",
        )

    return FileResponse(
        path=report_file,
        media_type="application/pdf",
        filename=report_file.name,
        headers={
            "X-Report-SHA256": pdf_sha256.lower(),
        },
    )