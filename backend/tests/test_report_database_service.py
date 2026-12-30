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


def create_evidence(evidence_id, filename):
    return SimpleNamespace(
        evidence_id=evidence_id,
        filename=filename,
        size_bytes=1000,
        vendor="Generic",
        hash_sha256="a" * 64,
        hash_md5="b" * 32,
        is_read_only=True,
        original_path=f"original/{filename}",
        forensic_copy_path=f"copies/{filename}",
    )


def test_database_report_verifies_evidence_and_records_export(
    tmp_path, monkeypatch
):
    configure_test_dependencies(monkeypatch, tmp_path)

    case = SimpleNamespace(
        case_id=42,
        case_number="FIR/2026/0412",
        investigator_name="Test Investigator",
        organization="State FSL Bhopal",
        evidence=[
            create_evidence(2, "camera_02.mp4"),
            create_evidence(1, "camera_01.mp4"),
        ],
        custody_blocks=[
            SimpleNamespace(
                block_number=1,
                action="CLOCK_OFFSET_SET",
                actor_name="SYSTEM",
                timestamp="2026-12-29T12:05:00Z",
                current_hash="e" * 64,
            ),
            SimpleNamespace(
                block_number=0,
                action="EVIDENCE_INGESTED",
                actor_name="SYSTEM",
                timestamp="2026-12-29T12:00:00Z",
                current_hash="f" * 64,
            ),
        ],
    )

    db = FakeDB(case)
    captured = {}

    def fake_verify_file_integrity(evidence):
        captured.setdefault("verified_ids", []).append(
            evidence.evidence_id
        )

        if evidence.evidence_id == 1:
            return {
                "is_valid": True,
                "tamper_detected": False,
                "checked_at": "2026-12-30T10:00:00Z",
            }

        return {
            "is_valid": False,
            "tamper_detected": True,
            "first_mutated_offset": "0x00000020",
            "checked_at": "2026-12-30T10:00:00Z",
        }

    def fake_build_report(
        case_data,
        evidence_items,
        custody_blocks,
        output_path,
        recovered_jpeg_path=None,
    ):
        captured["recovered_jpeg_path"] = recovered_jpeg_path
        captured["case_data"] = case_data
        captured["evidence_items"] = evidence_items
        captured["custody_blocks"] = custody_blocks

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        pdf_content = b"%PDF-1.4\nTest forensic report"
        output_path.write_bytes(pdf_content)

        digest = hashlib.sha256(pdf_content).hexdigest()

        return str(output_path), digest

    def fake_append_block(
        db_arg,
        case_id,
        actor,
        action,
        payload,
    ):
        captured["ledger_entry"] = {
            "db": db_arg,
            "case_id": case_id,
            "actor": actor,
            "action": action,
            "payload": payload,
        }

    monkeypatch.setattr(
        report_service,
        "verify_file_integrity",
        fake_verify_file_integrity,
    )

    monkeypatch.setattr(
        report_service,
        "build_case_report",
        fake_build_report,
    )

    monkeypatch.setattr(
        report_service,
        "append_block",
        fake_append_block,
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

    # Both evidence files must be checked.
    assert captured["verified_ids"] == [1, 2]

    # Check the evidence integrity results.
    evidence = captured["evidence_items"]

    assert evidence[0]["filename"] == "camera_01.mp4"
    assert evidence[0]["integrity_status"] == "VERIFIED"

    assert evidence[1]["filename"] == "camera_02.mp4"
    assert evidence[1]["integrity_status"] == "TAMPER DETECTED"
    assert evidence[1]["first_mutated_offset"] == "0x00000020"

    # Check case information.
    assert captured["case_data"]["case_number"] == "FIR/2026/0412"
    assert captured["case_data"]["investigator"] == "Test Investigator"
    assert captured["case_data"]["organization"] == "State FSL Bhopal"

    # Check deterministic custody ordering.
    assert [
        item["block_index"]
        for item in captured["custody_blocks"]
    ] == [0, 1]

    # The new export record must be appended after PDF generation.
    ledger = captured["ledger_entry"]

    assert ledger["db"] is db
    assert ledger["case_id"] == 42
    assert ledger["actor"] == "SYSTEM"
    assert ledger["action"] == "REPORT_EXPORTED"
    assert expected_path.name in ledger["payload"]
    assert digest in ledger["payload"]


def test_database_report_marks_unreadable_evidence_unavailable(
    tmp_path, monkeypatch
):
    configure_test_dependencies(monkeypatch, tmp_path)

    case = SimpleNamespace(
        case_id=42,
        case_number="FIR/2026/0413",
        investigator_name="Test Investigator",
        organization="State FSL Bhopal",
        evidence=[create_evidence(1, "missing.mp4")],
        custody_blocks=[],
    )

    db = FakeDB(case)
    captured = {}

    def fake_verify(evidence):
        raise FileNotFoundError("Evidence file not found")

    def fake_generate_report(**kwargs):
        captured["evidence_items"] = kwargs["evidence_items"]
        return str(tmp_path / "test.pdf"), "a" * 64

    def fake_append(*args):
        captured["export_recorded"] = True

    monkeypatch.setattr(
        report_service,
        "verify_file_integrity",
        fake_verify,
    )

    monkeypatch.setattr(
        report_service,
        "generate_case_report_from_data",
        fake_generate_report,
    )

    monkeypatch.setattr(
        report_service,
        "append_block",
        fake_append,
    )

    report_service.generate_case_report(db, 42)

    assert captured["evidence_items"][0]["integrity_status"] == "UNAVAILABLE"
    assert captured["export_recorded"] is True


def test_database_report_rejects_missing_case(
    tmp_path, monkeypatch
):
    configure_test_dependencies(monkeypatch, tmp_path)

    db = FakeDB(None)

    with pytest.raises(LookupError, match="Case 999 was not found"):
        report_service.generate_case_report(db, 999)
