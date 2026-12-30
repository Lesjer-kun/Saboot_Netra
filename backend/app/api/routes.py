import os
import shutil
import stat
import threading
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi import Path as UrlPath
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.custody.ledger import append_block, get_chain, verify_chain
from backend.app.database.session import get_db
from backend.app.hashing.integrity import (
    compute_hashes,
    matches_baseline,
    restore_copy,
    simulate_tamper,
    verify_file_integrity,
)
from backend.app.models.forensic_models import Camera, Case, Evidence
from backend.app.parsers.device_identifier import ADAPTERS, HEADER_SIZE, identify_vendor
from backend.app.schemas.forensic_schemas import (
    CameraOut,
    CaseCreate,
    CaseOut,
    EvidenceOut,
    OffsetUpdate,
)
from backend.app.services.demo_data import TIMELINE_EVENTS

router = APIRouter()

# The largest number SQLite can hold. A bigger ID in the URL would crash the query.
MAX_ID = 2**63 - 1

MAX_NAME_BYTES = 150
# Windows treats these as hardware devices, not files.
DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {f"{port}{n}" for port in ("COM", "LPT") for n in range(1, 10)}

# Verify, tamper and restore take turns, so none of them reads a half-written copy.
# The database is queried only after the lock is taken: a request that is still
# waiting must not hold one of the few database connections.
evidence_file_lock = threading.Lock()


def require_case(case_id: int = UrlPath(le=MAX_ID), db: Session = Depends(get_db)) -> Case:
    case = db.get(Case, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


def require_evidence(db: Session, evidence_id: int) -> Evidence:
    evidence = db.get(Evidence, evidence_id)
    if evidence is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return evidence


def require_file(path: str, label: str):
    if not Path(path).is_file():
        raise HTTPException(status_code=404, detail=f"{label} is missing on disk")


def record(db: Session, evidence: Evidence, action: str, result: dict):
    """Write an action on an evidence file to its case ledger."""
    payload = f"evidence_id={evidence.evidence_id} file={evidence.filename} sha256={result['sha256_disk']}"
    # There is no login yet, so no person can be named as the actor.
    append_block(db, evidence.case_id, "SYSTEM", action, payload)


def require_safe_original(evidence: Evidence):
    """Checks to run before writing to the working copy."""
    require_file(evidence.original_path, "Original evidence file")
    copy_path = evidence.forensic_copy_path
    # If both paths lead to one file, writing to the "copy" would change the original.
    if Path(copy_path).exists() and os.path.samefile(evidence.original_path, copy_path):
        raise HTTPException(status_code=409, detail="Forensic copy and original are the same file")
    if not matches_baseline(evidence, compute_hashes(evidence.original_path)):
        raise HTTPException(status_code=409, detail="Original evidence does not match its baseline hashes")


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


# ---------------------------------------------------------------------------
# Part 3: cases and vendor adapters
# ---------------------------------------------------------------------------


@router.get("/cases", response_model=list[CaseOut])
def list_cases(db: Session = Depends(get_db)):
    return db.scalars(select(Case).order_by(Case.created_at.desc(), Case.case_id.desc())).all()


@router.post("/cases", response_model=CaseOut, status_code=201)
def create_case(new_case: CaseCreate, db: Session = Depends(get_db)):
    # The model fills in status="ACTIVE" and the UTC created_at.
    case = Case(**new_case.model_dump())
    db.add(case)
    db.commit()
    append_block(db, case.case_id, "SYSTEM", "CASE_CREATED", case.case_number)
    return case


@router.get("/cases/{case_id}", response_model=CaseOut)
def get_case(case: Case = Depends(require_case)):
    return case


@router.get("/adapters")
def list_adapters():
    return ADAPTERS


@router.get("/cases/{case_id}/timeline")
def get_case_timeline(case: Case = Depends(require_case)):
    """Return cameras and their fixed timeline events."""

    cameras = sorted(case.cameras, key=lambda camera: camera.camera_id)
    camera_ids = {camera.camera_id for camera in cameras}

    camera_data = [
        {
            "camera_id": camera.camera_id,
            "case_id": camera.case_id,
            "channel_number": camera.channel_number,
            "name": camera.name,
            "clock_offset_seconds": camera.clock_offset_seconds,
            "resolution": camera.resolution,
            "fps": camera.fps,
        }
        for camera in cameras
    ]

    events = [
        event.copy()
        for event in TIMELINE_EVENTS
        if event["camera_id"] in camera_ids
    ]

    return {
        "cameras": camera_data,
        "events": events,
    }


@router.patch("/cameras/{camera_id}/offset", response_model=CameraOut)
def update_camera_offset(
    update: OffsetUpdate,
    camera_id: int = UrlPath(gt=0, le=MAX_ID),
    db: Session = Depends(get_db),
):
    camera = db.get(Camera, camera_id)

    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")

    old_offset = camera.clock_offset_seconds
    new_offset = update.clock_offset_seconds

    # Avoid unnecessary custody records when nothing changes.
    if old_offset == new_offset:
        return camera

    camera.clock_offset_seconds = new_offset

    payload = (
        f"camera_id={camera.camera_id} "
        f"camera_name={camera.name} "
        f"old_offset_seconds={old_offset} "
        f"new_offset_seconds={new_offset}"
    )

    # This commits both the camera update and custody record.
    append_block(
        db,
        camera.case_id,
        "SYSTEM",
        "CLOCK_OFFSET_SET",
        payload,
    )

    db.refresh(camera)
    return camera


# ---------------------------------------------------------------------------
# Part 4: write-blocked evidence ingestion
# ---------------------------------------------------------------------------


def require_upload(file: UploadFile) -> str:
    """Return a safe file name for the upload, or stop with 400."""
    # Keep only the last part, so a name like "../../x" cannot leave the case folder.
    name = Path(file.filename or "").name
    if name in ("", "..") or any(char in '<>:"\\|?*' or ord(char) < 32 for char in name):
        raise HTTPException(status_code=400, detail="Invalid file name")
    # The limit leaves room for the storage folders inside the Windows path length.
    if len(name.encode("utf-8")) > MAX_NAME_BYTES:
        raise HTTPException(status_code=400, detail="File name is too long")
    if name.split(".")[0].strip().upper() in DEVICE_NAMES:
        raise HTTPException(status_code=400, detail="File name is reserved by Windows")
    if not file.file.read(1):
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    file.file.seek(0)
    return name


def evidence_path(folder: str, case_id: int, name: str) -> Path:
    path = Path(settings.storage_dir, "evidence", folder, str(case_id), name)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save_original(file: UploadFile, path: Path):
    """Stream the upload to disk, then lock it read-only (the "write-block")."""
    try:
        # "xb" refuses to open an existing file, so stored evidence is never overwritten.
        with open(path, "xb") as target:
            shutil.copyfileobj(file.file, target)
    except FileExistsError:
        raise HTTPException(status_code=400, detail="This case already has a file with that name")
    os.chmod(path, stat.S_IREAD)


@router.post("/cases/{case_id}/evidence", response_model=EvidenceOut)
def ingest_evidence(
    file: UploadFile = File(),
    evidence_type: str = Form(),
    case: Case = Depends(require_case),
    db: Session = Depends(get_db),
):
    name = require_upload(file)
    original = evidence_path("original", case.case_id, name)
    save_original(file, original)
    copy = evidence_path("forensic_copies", case.case_id, name)
    shutil.copyfile(original, copy)  # copies bytes only, so the working copy stays writable

    with open(original, "rb") as stored:
        vendor = identify_vendor(stored.read(HEADER_SIZE))["vendor"]
    sha256, md5 = compute_hashes(original)
    evidence = Evidence(
        case_id=case.case_id, filename=name, evidence_type=evidence_type, size_bytes=original.stat().st_size,
        vendor=vendor, hash_sha256=sha256, hash_md5=md5, is_read_only=True,
        original_path=original.as_posix(), forensic_copy_path=copy.as_posix(),
    )
    db.add(evidence)
    db.commit()
    append_block(db, case.case_id, "SYSTEM", "EVIDENCE_INGESTED", f"{name} sha256={sha256}")
    append_block(db, case.case_id, "SYSTEM", "HASH_BASELINE", f"sha256={sha256} md5={md5}")
    return evidence


@router.get("/cases/{case_id}/evidence", response_model=list[EvidenceOut])
def list_evidence(case: Case = Depends(require_case), db: Session = Depends(get_db)):
    query = select(Evidence).where(Evidence.case_id == case.case_id).order_by(Evidence.evidence_id)
    return db.scalars(query).all()


# ---------------------------------------------------------------------------
# Parts 5 and 6: ledger and integrity
# ---------------------------------------------------------------------------


@router.get("/cases/{case_id}/ledger")
def get_ledger(case: Case = Depends(require_case), db: Session = Depends(get_db)):
    return [
        {
            "block_number": block.block_number,
            "previous_hash": block.previous_hash,
            "current_hash": block.current_hash,
            "timestamp": block.timestamp,
            "actor_name": block.actor_name,
            "action": block.action,
            "payload": block.payload,
        }
        for block in get_chain(db, case.case_id)
    ]


@router.post("/cases/{case_id}/ledger/verify")
def verify_ledger(case: Case = Depends(require_case), db: Session = Depends(get_db)):
    return verify_chain(db, case.case_id)


@router.post("/cases/{case_id}/ledger/tamper-demo")
def tamper_ledger(case: Case = Depends(require_case), db: Session = Depends(get_db)):
    # Demo only: edit a stored block without re-hashing it, so the next verify fails.
    # There is no undo, which is the point of the ledger.
    blocks = get_chain(db, case.case_id)
    if len(blocks) < 3:
        raise HTTPException(status_code=400, detail="The ledger needs at least 3 blocks for this demo")

    blocks[2].actor_name = "UNKNOWN ACTOR"
    db.commit()
    return {"tampered_block_index": 2}


@router.post("/evidence/{evidence_id}/verify")
def verify_evidence(evidence_id: int = UrlPath(le=MAX_ID), db: Session = Depends(get_db)):
    with evidence_file_lock:
        evidence = require_evidence(db, evidence_id)
        require_file(evidence.original_path, "Original evidence file")
        require_file(evidence.forensic_copy_path, "Forensic copy")
        result = verify_file_integrity(evidence)
        record(db, evidence, "TAMPER_DETECTED" if result["tamper_detected"] else "INTEGRITY_VERIFIED", result)
        return result


@router.post("/evidence/{evidence_id}/simulate-tamper")
def tamper_evidence(evidence_id: int = UrlPath(le=MAX_ID), db: Session = Depends(get_db)):
    with evidence_file_lock:
        evidence = require_evidence(db, evidence_id)
        require_safe_original(evidence)
        require_file(evidence.forensic_copy_path, "Forensic copy")
        if evidence.size_bytes == 0:
            raise HTTPException(status_code=400, detail="An empty file has no byte to change")

        # Start from a clean copy, otherwise a second click would flip the same bit back.
        restore_copy(evidence.original_path, evidence.forensic_copy_path)
        simulate_tamper(evidence.forensic_copy_path)
        result = verify_file_integrity(evidence)
        record(db, evidence, "TAMPER_SIMULATED", result)
        return result


@router.post("/evidence/{evidence_id}/restore-copy")
def restore_evidence_copy(evidence_id: int = UrlPath(le=MAX_ID), db: Session = Depends(get_db)):
    with evidence_file_lock:
        evidence = require_evidence(db, evidence_id)
        require_safe_original(evidence)
        restore_copy(evidence.original_path, evidence.forensic_copy_path)
        result = verify_file_integrity(evidence)
        record(db, evidence, "COPY_RESTORED", result)
        return result
