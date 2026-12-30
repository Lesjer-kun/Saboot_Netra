
import hashlib
import os
import stat
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app.api import reports_routes, routes
from backend.app.custody.ledger import append_block
from backend.app.database.session import Base
from backend.app.hashing.integrity import compute_hashes
from backend.app.models.forensic_models import Case, Camera, Evidence, CustodyBlock


# ---------------------------------------------------------------------------
# Test application and isolated database
# ---------------------------------------------------------------------------

@pytest.fixture
def platform(tmp_path, monkeypatch):
    """
    Create an isolated FastAPI application, SQLite database and storage folder.

    No actual project database or evidence files are modified.
    """

    database_path = tmp_path / "forensic_test.sqlite"
    database_url = f"sqlite:///{database_path.as_posix()}"

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(
        routes.settings,
        "storage_dir",
        str(storage_dir),
    )

    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.include_router(reports_routes.router, prefix="/api")

    app.dependency_overrides[routes.get_db] = override_db
    app.dependency_overrides[reports_routes.get_report_db] = override_db

    try:
        with TestClient(app) as client:
            yield SimpleNamespace(
                client=client,
                session_factory=TestSessionLocal,
                storage_dir=storage_dir,
            )
    finally:
        engine.dispose()


def create_test_case(client):
    """Create a fresh case through the actual case API."""

    response = client.post(
        "/api/cases",
        json={
            "case_number": "SN-FORENSIC-TEST-001",
            "name": "Forensic Platform Integration Test",
            "investigator_name": "Test Investigator",
            "organization": "Saboot Netra Testing",
            "priority": "LOW",
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


def upload_test_evidence(client, case_id):
    """Upload deterministic synthetic evidence through the real API."""

    payload = (
        b"SABOOT_NETRA_SYNTHETIC_EVIDENCE\x00"
        + bytes(range(256)) * 4
        + b"\x00END_OF_TEST_EVIDENCE"
    )

    response = client.post(
        f"/api/cases/{case_id}/evidence",
        files={
            "file": (
                "synthetic_test.bin",
                payload,
                "application/octet-stream",
            )
        },
        data={
            "evidence_type": "video",
        },
    )

    assert response.status_code == 200, response.text

    return response.json(), payload


# ---------------------------------------------------------------------------
# Showcase Test 1: SHA-256 and MD5 hash verification
# ---------------------------------------------------------------------------

def test_hashes_match_hashlib(platform):
    """Verify ingestion hashes match hashlib using the test API."""

    case = create_test_case(platform.client)
    evidence, payload = upload_test_evidence(
        platform.client,
        case["case_id"],
    )

    expected_sha256 = hashlib.sha256(payload).hexdigest()
    expected_md5 = hashlib.md5(payload).hexdigest()

    assert evidence["hash_sha256"] == expected_sha256
    assert evidence["hash_md5"] == expected_md5

    assert len(evidence["hash_sha256"]) == 64
    assert len(evidence["hash_md5"]) == 32

# ---------------------------------------------------------------------------
# Showcase Test 2: Evidence ingestion and write protection
# ---------------------------------------------------------------------------

def test_evidence_ingestion_creates_original_and_forensic_copy(platform):
    """
    Verify that ingestion stores an original file and a separate,
    read-only original plus an independently writable forensic copy.
    """

    client = platform.client

    case = create_test_case(client)
    result, payload = upload_test_evidence(client, case["case_id"])

    original = os.path.abspath(result["original_path"])
    forensic_copy = os.path.abspath(result["forensic_copy_path"])

    assert result["case_id"] == case["case_id"]
    assert result["is_read_only"] is True

    assert os.path.isfile(original)
    assert os.path.isfile(forensic_copy)

    assert not os.path.samefile(original, forensic_copy)

    assert open(original, "rb").read() == payload
    assert open(forensic_copy, "rb").read() == payload

    # Confirm that the original file has no write permission.
    original_mode = stat.S_IMODE(os.stat(original).st_mode)

    assert not (original_mode & stat.S_IWRITE)

    expected_sha256, expected_md5 = compute_hashes(original)

    assert result["hash_sha256"] == expected_sha256
    assert result["hash_md5"] == expected_md5

    evidence_response = client.get(
        f"/api/cases/{case['case_id']}/evidence"
    )

    assert evidence_response.status_code == 200

    evidence_records = evidence_response.json()

    assert len(evidence_records) == 1
    assert evidence_records[0]["evidence_id"] == result["evidence_id"]


# ---------------------------------------------------------------------------
# Showcase Test 3: Tampering detection and forensic-copy restoration
# ---------------------------------------------------------------------------

def test_simulated_tampering_is_detected(platform):
    """
    Verify that modifying the forensic copy is detected
    without changing the original evidence.
    """

    client = platform.client

    case = create_test_case(client)
    evidence, payload = upload_test_evidence(client, case["case_id"])

    original_path = evidence["original_path"]
    copy_path = evidence["forensic_copy_path"]

    original_before = open(original_path, "rb").read()

    response = client.post(
        f"/api/evidence/{evidence['evidence_id']}/simulate-tamper"
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert result["is_valid"] is False
    assert result["tamper_detected"] is True
    assert result["original_intact"] is True
    assert "first_mutated_offset" in result

    # Only the forensic copy should have changed.
    assert open(original_path, "rb").read() == original_before
    assert open(copy_path, "rb").read() != payload

    # Restore the forensic copy.
    restore_response = client.post(
        f"/api/evidence/{evidence['evidence_id']}/restore-copy"
    )

    assert restore_response.status_code == 200

    restored = restore_response.json()

    assert restored["is_valid"] is True
    assert restored["tamper_detected"] is False
    assert restored["original_intact"] is True

    assert open(copy_path, "rb").read() == payload
    assert open(original_path, "rb").read() == original_before


# ---------------------------------------------------------------------------
# Showcase Test 4: Custody-block hash chaining
# ---------------------------------------------------------------------------

def test_custody_blocks_link_to_previous_hash(platform):
    """Verify that each custody block links to the preceding block."""

    client = platform.client

    case = create_test_case(client)
    case_id = case["case_id"]

    # Case creation automatically generates the first custody block.
    with platform.session_factory() as db:
        append_block(
            db,
            case_id,
            "TEST_INVESTIGATOR",
            "TEST_ACTION_ONE",
            "First integration test action",
        )

        append_block(
            db,
            case_id,
            "TEST_INVESTIGATOR",
            "TEST_ACTION_TWO",
            "Second integration test action",
        )

    response = client.get(
        f"/api/cases/{case_id}/ledger"
    )

    assert response.status_code == 200

    blocks = response.json()

    assert len(blocks) == 3

    # First block must point to the genesis hash.
    assert blocks[0]["previous_hash"] == "0" * 64

    # Each later block must point to the preceding block.
    for index in range(1, len(blocks)):
        assert blocks[index]["previous_hash"] == (
            blocks[index - 1]["current_hash"]
        )

    # Block numbers must be sequential.
    assert [
        block["block_number"] for block in blocks
    ] == [0, 1, 2]

    verification = client.post(
        f"/api/cases/{case_id}/ledger/verify"
    )

    assert verification.status_code == 200
    assert verification.json()["valid"] is True


# ---------------------------------------------------------------------------
# Showcase Test 5: Ledger tamper demonstration
# ---------------------------------------------------------------------------

def test_ledger_tampering_is_detected_at_block_two(platform):
    """
    Verify that the tamper demonstration changes block 2
    and that subsequent chain verification detects it.
    """

    client = platform.client

    case = create_test_case(client)
    case_id = case["case_id"]

    # Create at least three blocks for the demonstration.
    with platform.session_factory() as db:
        append_block(
            db,
            case_id,
            "SYSTEM",
            "TEST_ACTION_ONE",
            "First test block",
        )

        append_block(
            db,
            case_id,
            "SYSTEM",
            "TEST_ACTION_TWO",
            "Second test block",
        )

    tamper_response = client.post(
        f"/api/cases/{case_id}/ledger/tamper-demo"
    )

    assert tamper_response.status_code == 200

    assert tamper_response.json()["tampered_block_index"] == 2

    verification = client.post(
        f"/api/cases/{case_id}/ledger/verify"
    )

    assert verification.status_code == 200

    result = verification.json()

    assert result["valid"] is False
    assert result["broken_block_index"] == 2
    assert "recomputed hash differs" in result["reason"]


# ---------------------------------------------------------------------------
# Showcase Test 6: PDF report endpoint
# ---------------------------------------------------------------------------

def test_report_endpoint_returns_valid_pdf(platform):
    """
    Verify actual database-backed PDF generation, PDF SHA-256
    and the report-export custody record.
    """

    client = platform.client

    case = create_test_case(client)
    case_id = case["case_id"]

    response = client.post(
        f"/api/cases/{case_id}/report"
    )

    assert response.status_code == 200

    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")

    expected_hash = response.headers["x-report-sha256"]
    actual_hash = hashlib.sha256(response.content).hexdigest()

    assert expected_hash == actual_hash
    assert len(actual_hash) == 64

    # Verify that the successful export was recorded.
    ledger_response = client.get(
        f"/api/cases/{case_id}/ledger"
    )

    assert ledger_response.status_code == 200

    blocks = ledger_response.json()

    report_exports = [
        block for block in blocks
        if block["action"] == "REPORT_EXPORTED"
    ]

    assert len(report_exports) == 1

    assert actual_hash in report_exports[0]["payload"]

    # Verify that the complete custody chain remains valid.
    verification = client.post(
        f"/api/cases/{case_id}/ledger/verify"
    )

    assert verification.status_code == 200
    assert verification.json()["valid"] is True
