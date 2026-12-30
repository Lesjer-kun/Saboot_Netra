import os
import threading
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi import Path as UrlPath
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
from backend.app.models.forensic_models import Case, Evidence

router = APIRouter()

# The largest number SQLite can hold. A bigger ID in the URL would crash the query.
MAX_ID = 2**63 - 1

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
