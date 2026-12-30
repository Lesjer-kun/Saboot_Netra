
import re
from datetime import datetime, timezone
from pathlib import Path

from backend.app.reports.pdf_generator import build_case_report

from backend.app.custody.ledger import append_block
from backend.app.hashing.integrity import verify_file_integrity


def _safe_case_number(case_number):
    """Convert a case number into a safe filename component."""
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(case_number))
    safe = safe.strip("_")

    if not safe:
        raise ValueError("Case number cannot produce a valid filename.")

    return safe


def generate_case_report_from_data(
    case_data,
    evidence_items,
    custody_blocks,
    storage_root="storage/reports",
    recovered_jpeg_path=None,
):
    """
    Generate and store a Section 65B PDF from prepared data.

    This function is independent of the database.

    Returns:
        tuple: (PDF path, SHA-256 hex digest)
    """
    if not isinstance(case_data, dict):
        raise TypeError("case_data must be a dictionary.")

    case_number = case_data.get("case_number")

    if not case_number:
        raise ValueError("Case number is required to generate a report.")

    safe_number = _safe_case_number(case_number)

    reports_dir = Path(storage_root)
    reports_dir.mkdir(parents=True, exist_ok=True)

    output_path = reports_dir / f"{safe_number}_Section65B.pdf"

    return build_case_report(
        case_data=case_data,
        evidence_items=evidence_items,
        custody_blocks=custody_blocks,
        output_path=output_path,
        recovered_jpeg_path=recovered_jpeg_path,
    )


def _load_integration_dependencies():
    """
    Load actual application models and settings.

    Imports are delayed so independent PDF tests can run before
    Parts 1 and 2 are integrated into this branch.
    """
    try:
        from backend.app.core.config import settings
        from backend.app.models.forensic_models import Case
    except ImportError as exc:
        raise RuntimeError(
            "Database-backed reports require the integrated "
            "backend configuration and Case model."
        ) from exc

    return Case, settings


def generate_case_report(
    db,
    case_id,
    recovered_jpeg_path=None,
):
    """
    Generate a Section 65B report using actual database records.

    Verifies evidence integrity before generating the PDF.
    Records successful report exports in the custody ledger.
    """
    Case, settings = _load_integration_dependencies()

    case = db.get(Case, case_id)

    if case is None:
        raise LookupError(f"Case {case_id} was not found.")

    evidence_records = sorted(
        list(case.evidence or []),
        key=lambda item: item.evidence_id,
    )

    custody_records = sorted(
        list(case.custody_blocks or []),
        key=lambda item: item.block_number,
    )

    report_date = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    case_data = {
        "case_number": case.case_number,
        "investigator": case.investigator_name,
        "organization": case.organization,
        "report_date": report_date,
        "examiner_name": case.investigator_name,
    }

    evidence_items = []

    for item in evidence_records:
        try:
            integrity = verify_file_integrity(item)

            if integrity["is_valid"]:
                integrity_status = "VERIFIED"
            elif integrity["tamper_detected"]:
                integrity_status = "TAMPER DETECTED"
            else:
                integrity_status = "UNAVAILABLE"

        except OSError:
            # Missing or unreadable files cannot be verified.
            integrity = {}
            integrity_status = "UNAVAILABLE"

        evidence_items.append({
            "filename": item.filename,
            "size_bytes": item.size_bytes,
            "vendor": item.vendor,
            "hash_sha256": item.hash_sha256,
            "hash_md5": item.hash_md5,
            "is_read_only": item.is_read_only,
            "integrity_status": integrity_status,
            "first_mutated_offset": integrity.get(
                "first_mutated_offset"
            ),
            "integrity_checked_at": integrity.get("checked_at"),
        })

    custody_blocks = [
        {
            "block_index": item.block_number,
            "action": item.action,
            "actor": item.actor_name,
            "timestamp": item.timestamp,
            "current_hash": item.current_hash,
        }
        for item in custody_records
    ]

    reports_dir = Path(settings.storage_dir) / "reports"

    pdf_path, pdf_sha256 = generate_case_report_from_data(
        case_data=case_data,
        evidence_items=evidence_items,
        custody_blocks=custody_blocks,
        storage_root=reports_dir,
        recovered_jpeg_path=recovered_jpeg_path,
    )

    # Record the completed PDF export in the actual custody ledger.
    append_block(
        db,
        case.case_id,
        "SYSTEM",
        "REPORT_EXPORTED",
        f"filename={Path(pdf_path).name} sha256={pdf_sha256}",
    )

    return pdf_path, pdf_sha256