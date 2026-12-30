
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from backend.app.reports import report_service


router = APIRouter(tags=["reports"])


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
    db=Depends(get_report_db),
):
    """
    Generate a Section 65B case report and return the PDF.

    The response includes X-Report-SHA256 for integrity verification.
    """
    try:
        pdf_path, pdf_sha256 = report_service.generate_case_report(
            db=db,
            case_id=case_id,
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
