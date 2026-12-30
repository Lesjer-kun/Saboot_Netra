
import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.app.reports import report_service


class FakeDB:
    def __init__(self, case):
        self.case = case
        self.requested_model = None
        self.requested_id = None

    def get(self, model, case_id):
        self.requested_model = model
        self.requested_id = case_id
        return self.case


def create_evidence(evidence_id, filename):
    return SimpleNamespace(
        evidence_id=evidence_id,
        filename=filename,
        size_bytes=1000,
        vendor="Generic",
        hash_sha256="a" * 64,
        hash_md5="b" * 32,
        is_read_only=True,
    )


def test_database_report_generates_pdf_and_records_export(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        report_service,
        "settings",
        SimpleNamespace(storage_dir=str(tmp_path / "storage")),
    )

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

    pdf_content = b"%PDF-1.4\nTest forensic report"
    expected_digest = hashlib.sha256(pdf_content).hexdigest()

    def fake_generate_report(
        case_data,
        evidence_items,
        custody_blocks,
        storage_root,
        recovered_jpeg_path=None,
    ):
        captured["case_data"] = case_data
        captured["evidence_items"] = evidence_items
        captured["custody_blocks"] = custody_blocks
        captured["recovered_jpeg_path"] = recovered_jpeg_path

        output_path = (
            Path(storage_root)
            / "FIR_2026_0412_Section65B.pdf"
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(pdf_content)

        return str(output_path), expected_digest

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
        "generate_case_report_from_data",
        fake_generate_report,
    )

    monkeypatch.setattr(
        report_service,
        "append_block",
        fake_append_block,
    )

    recovered_image = tmp_path / "recovered.jpg"

    pdf_path, digest = report_service.generate_case_report(
        db,
        42,
        recovered_jpeg_path=recovered_image,
    )

    expected_path = (
        tmp_path
        / "storage"
        / "reports"
        / "FIR_2026_0412_Section65B.pdf"
    )

    assert expected_path.exists()
    assert pdf_path == str(expected_path)
    assert expected_path.read_bytes() == pdf_content

    assert digest == expected_digest
    assert digest == hashlib.sha256(
        expected_path.read_bytes()
    ).hexdigest()

    assert db.requested_model is report_service.Case
    assert db.requested_id == 42

    # Evidence must be ordered by its ID.
    evidence = captured["evidence_items"]

    assert [item["filename"] for item in evidence] == [
        "camera_01.mp4",
        "camera_02.mp4",
    ]

    assert all(
        set(item) == {
            "filename",
            "size_bytes",
            "vendor",
            "hash_sha256",
            "hash_md5",
            "is_read_only",
        }
        for item in evidence
    )

    # Custody records must be ordered by block number.
    assert [
        block["block_index"]
        for block in captured["custody_blocks"]
    ] == [0, 1]

    assert captured["case_data"]["case_number"] == "FIR/2026/0412"
    assert captured["case_data"]["investigator"] == "Test Investigator"
    assert captured["case_data"]["organization"] == "State FSL Bhopal"

    assert captured["recovered_jpeg_path"] == recovered_image

    # The completed PDF must be recorded in the custody ledger.
    ledger = captured["ledger_entry"]

    assert ledger["db"] is db
    assert ledger["case_id"] == 42
    assert ledger["actor"] == "SYSTEM"
    assert ledger["action"] == "REPORT_EXPORTED"
    assert expected_path.name in ledger["payload"]
    assert digest in ledger["payload"]


def test_database_report_rejects_missing_case():
    db = FakeDB(None)

    with pytest.raises(LookupError, match="Case 999 was not found"):
        report_service.generate_case_report(db, 999)
