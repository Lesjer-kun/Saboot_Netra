
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from backend.app.database.session import get_db
from backend.app.recovery import carver
from backend.app.reports import report_service


router = APIRouter(tags=["reports"])

RECOVERED_JPEG_PATTERN = re.compile(
    r"jpeg_[0-9]+_[0-9a-f]{64}\.jpg"
)


def get_recovered_jpeg(name):
    """Return a valid recovered JPEG path, if one was requested."""

    if name is None:
        return None

    if not RECOVERED_JPEG_PATTERN.fullmatch(name):
        raise HTTPException(status_code=404, detail="Recovered image not found.")

    root = carver.RECOVERED_DIR.resolve()
    image_path = (root / name).resolve()

    if image_path.parent != root or not image_path.is_file():
        raise HTTPException(status_code=404, detail="Recovered image not found.")

    return image_path


@router.post(
    "/cases/{case_id}/report",
    response_class=FileResponse,
)
def download_case_report(
    case_id: int,
    recovered_jpeg: str | None = None,
    db=Depends(get_db),
):
    """Generate and download a Section 65B PDF report."""

    image_path = get_recovered_jpeg(recovered_jpeg)

    try:
        if image_path is None:
            pdf_path, pdf_sha256 = report_service.generate_case_report(
                db, case_id
            )
        else:
            pdf_path, pdf_sha256 = report_service.generate_case_report(
                db, case_id, image_path
            )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=Path(pdf_path).name,
        headers={"X-Report-SHA256": pdf_sha256},
    )
