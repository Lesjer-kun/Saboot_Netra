
import re
from datetime import datetime, timezone
from pathlib import Path

from backend.app.reports.pdf_generator import build_case_report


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


def generate_case_report(db, case_id):
    """
    Generate a Section 65B report using the actual database records.

    Args:
        db: An open SQLAlchemy database session.
        case_id: Primary key of the requested case.

    Returns:
        tuple: (PDF path, SHA-256 hex digest)

    Note:
        REPORT_EXPORTED ledger insertion is intentionally deferred
        until the actual Part 6 ledger service is integrated.
    """
    Case, settings = _load_integration_dependencies()

    case = db.get(Case, case_id)

    if case is None:
        raise LookupError(f"Case {case_id} was not found.")

    # Sort records to keep report output consistent.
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

    evidence_items = [
        {
            "filename": item.filename,
            "size_bytes": item.size_bytes,
            "vendor": item.vendor,
            "hash_sha256": item.hash_sha256,
            "hash_md5": item.hash_md5,
            "is_read_only": item.is_read_only,
        }
        for item in evidence_records
    ]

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

    return generate_case_report_from_data(
        case_data=case_data,
        evidence_items=evidence_items,
        custody_blocks=custody_blocks,
        storage_root=reports_dir,
    )
