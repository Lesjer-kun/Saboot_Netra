"""Recovery upload and download API."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from backend.app.recovery import carver


router = APIRouter(prefix="/recovery", tags=["recovery"])

UPLOAD_CHUNK_SIZE = 1024 * 1024

RECOVERED_JPEG_PATTERN = re.compile(
    r"jpeg_[0-9]+_[0-9a-f]{64}\.jpg"
)


@router.post("/carve")
async def carve_upload(file: UploadFile = File(...)):
    """Upload evidence, scan it and remove the temporary upload."""

    try:
        with tempfile.TemporaryDirectory(
            prefix="saboot_carve_"
        ) as temporary_directory:

            temporary_path = (
                Path(temporary_directory) / "evidence.upload"
            )

            with temporary_path.open("wb") as destination:
                while True:
                    chunk = await file.read(UPLOAD_CHUNK_SIZE)

                    if not chunk:
                        break

                    destination.write(chunk)

            fragments = await run_in_threadpool(
                carver.scan_signatures,
                temporary_path,
            )

            return {"fragments": fragments}

    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to process uploaded evidence.",
        ) from exc

    finally:
        await file.close()


@router.get("/download/{name}")
def download_recovered_fragment(name: str):
    """Download a recovered JPEG without allowing arbitrary file access."""

    if not RECOVERED_JPEG_PATTERN.fullmatch(name):
        raise HTTPException(
            status_code=404,
            detail="Recovered fragment not found.",
        )

    recovered_root = carver.RECOVERED_DIR.resolve()
    recovered_file = (recovered_root / name).resolve()

    if (
        recovered_file.parent != recovered_root
        or not recovered_file.is_file()
    ):
        raise HTTPException(
            status_code=404,
            detail="Recovered fragment not found.",
        )

    return FileResponse(
        path=recovered_file,
        media_type="image/jpeg",
        filename=name,
    )