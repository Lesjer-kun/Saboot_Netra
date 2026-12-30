
import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.reports import report_service


class FakeCase:
    """Temporary test model representing the actual Case model."""


class FakeDB:
    """Small database-session substitute for isolated unit tests."""

    def __init__(self, case):
        self.case = case
        self.requested_model = None
        self.requested_id = None

    def get(self, model, case_id):
        self.requested_model = model
        self.requested_id = case_id
        return self.case


def configure_test_dependencies(monkeypatch, tmp_path):
    settings = SimpleNamespace(
        storage_dir=str(tmp_path / "storage")
    )

    monkeypatch.setattr(
        report_service,
        "_load_integration_dependencies",
        lambda: (FakeCase, settings),
    )


def test_database_report_maps_records_and_generates_pdf(
    tmp_path, monkeypatch
):
    configure_test_dependencies(monkeypatch, tmp_path)

    case = SimpleNamespace(
        case_number="FIR/2026/0412",
        investigator_name="Test Investigator",
        organization="State FSL Bhopal",
        evidence=[
            SimpleNamespace(
                evidence_id=2,
                filename="camera_02.mp4",
                size_bytes=2000,
                vendor="Dahua",
                hash_sha256="b" * 64,
                hash_md5="d" * 32,
                is_read_only=True,
            ),
            SimpleNamespace(
                evidence_id=1,
                filename="camera_01.mp4",
                size_bytes=1000,
                vendor="Hikvision",
                hash_sha256="a" * 64,
                hash_md5="c" * 32,
                is_read_only=True,
            ),
        ],
        custody_blocks=[
            SimpleNamespace(
                block_number=1,
                action="EVIDENCE_EXPORTED",
                actor_name="Investigator",
                timestamp="2026-12-29T12:05:00Z",
                current_hash="e" * 64,
            ),
            SimpleNamespace(
                block_number=0,
                action="EVIDENCE_INGESTED",
                actor_name="Admin",
                timestamp="2026-12-29T12:00:00Z",
                current_hash="f" * 64,
            ),
        ],
    )

    db = FakeDB(case)
    captured = {}

    def fake_build_report(
        case_data,
        evidence_items,
        custody_blocks,
        output_path,
    ):
        captured["case_data"] = case_data
        captured["evidence_items"] = evidence_items
        captured["custody_blocks"] = custody_blocks

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        pdf_content = b"%PDF-1.4\nTest PDF"
        output_path.write_bytes(pdf_content)

        digest = hashlib.sha256(pdf_content).hexdigest()

        return str(output_path), digest

    monkeypatch.setattr(
        report_service,
        "build_case_report",
        fake_build_report,
    )

    pdf_path, digest = report_service.generate_case_report(db, 42)

    expected_path = (
        tmp_path
        / "storage"
        / "reports"
        / "FIR_2026_0412_Section65B.pdf"
    )

    assert expected_path.exists()
    assert pdf_path == str(expected_path)
    assert digest == hashlib.sha256(expected_path.read_bytes()).hexdigest()

    assert db.requested_model is FakeCase
    assert db.requested_id == 42

    assert captured["case_data"]["case_number"] == "FIR/2026/0412"
    assert captured["case_data"]["investigator"] == "Test Investigator"
    assert captured["case_data"]["organization"] == "State FSL Bhopal"
    assert captured["case_data"]["examiner_name"] == "Test Investigator"

    # Verify deterministic ordering.
    assert [
        item["filename"] for item in captured["evidence_items"]
    ] == ["camera_01.mp4", "camera_02.mp4"]

    assert [
        item["block_index"] for item in captured["custody_blocks"]
    ] == [0, 1]

    assert captured["custody_blocks"][0]["action"] == "EVIDENCE_INGESTED"


def test_database_report_rejects_missing_case(
    tmp_path, monkeypatch
):
    configure_test_dependencies(monkeypatch, tmp_path)

    db = FakeDB(None)

    with pytest.raises(LookupError, match="Case 999 was not found"):
        report_service.generate_case_report(db, 999)
