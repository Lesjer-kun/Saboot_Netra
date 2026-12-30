
import hashlib
import pytest

from backend.app.reports.pdf_generator import build_case_report
from backend.app.reports.report_service import (
    generate_case_report_from_data,
)

def test_pdf_report_is_generated_and_hashed(tmp_path):
    case_data = {
        "case_number": "SN-2026-001",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-29",
        "examiner_name": "Test Examiner",
    }

    evidence_items = [
        {
            "filename": "camera_01.mp4",
            "size_bytes": 102400,
            "vendor": "Hikvision",
            "hash_sha256": "a" * 64,
            "hash_md5": "b" * 32,
            "is_read_only": True,
        }
    ]

    custody_blocks = [
        {
            "block_index": 0,
            "action": "EVIDENCE_INGESTED",
            "actor": "Test Investigator",
            "timestamp": "2026-12-29T12:00:00Z",
            "current_hash": "c" * 64,
        }
    ]

    output = tmp_path / "SN-2026-001_Section65B.pdf"

    pdf_path, digest = build_case_report(
        case_data,
        evidence_items,
        custody_blocks,
        output,
    )

    pdf_file = output.read_bytes()

    assert pdf_path == str(output)
    assert output.exists()
    assert pdf_file.startswith(b"%PDF")
    assert len(digest) == 64
    assert digest == hashlib.sha256(pdf_file).hexdigest()


def test_pdf_report_handles_empty_tables(tmp_path):
    case_data = {
        "case_number": "SN-EMPTY-001",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-29",
        "examiner_name": "Test Examiner",
    }

    output = tmp_path / "empty_report.pdf"

    pdf_path, digest = build_case_report(
        case_data,
        [],
        [],
        output,
    )

    assert output.exists()
    assert output.read_bytes().startswith(b"%PDF")
    assert len(digest) == 64



def test_report_service_saves_report_with_required_filename(tmp_path):
    case_data = {
        "case_number": "SN-2026-015",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-29",
        "examiner_name": "Test Examiner",
    }

    pdf_path, digest = generate_case_report_from_data(
        case_data,
        [],
        [],
        storage_root=tmp_path / "reports",
    )

    expected_path = (
        tmp_path / "reports" / "SN-2026-015_Section65B.pdf"
    )

    assert expected_path.exists()
    assert pdf_path == str(expected_path)
    assert expected_path.read_bytes().startswith(b"%PDF")
    assert len(digest) == 64


def test_report_service_sanitizes_case_number(tmp_path):
    case_data = {
        "case_number": "../SN-2026-016",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-29",
        "examiner_name": "Test Examiner",
    }

    pdf_path, digest = generate_case_report_from_data(
        case_data,
        [],
        [],
        storage_root=tmp_path / "reports",
    )

    expected_path = (
        tmp_path / "reports" / "SN-2026-016_Section65B.pdf"
    )

    assert expected_path.exists()
    assert pdf_path == str(expected_path)
    assert len(digest) == 64


def test_report_service_rejects_missing_case_number(tmp_path):
    case_data = {
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
    }

    with pytest.raises(ValueError, match="Case number is required"):
        generate_case_report_from_data(
            case_data,
            [],
            [],
            storage_root=tmp_path / "reports",
        )


def test_pdf_report_embeds_recovered_jpeg_thumbnail(tmp_path):
    import hashlib
    from PIL import Image

    image_path = tmp_path / "recovered_test.jpg"

    Image.new(
        "RGB",
        (320, 180),
        (40, 120, 180),
    ).save(image_path, format="JPEG")

    output = tmp_path / "thumbnail_report.pdf"

    case_data = {
        "case_number": "SN-THUMB-001",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-30",
        "examiner_name": "Test Examiner",
    }

    pdf_path, digest = build_case_report(
        case_data=case_data,
        evidence_items=[],
        custody_blocks=[],
        output_path=output,
        recovered_jpeg_path=image_path,
    )

    pdf_bytes = output.read_bytes()

    assert pdf_bytes.startswith(b"%PDF")
    assert b"/Subtype /Image" in pdf_bytes
    assert len(digest) == 64
    assert digest == hashlib.sha256(pdf_bytes).hexdigest()


def test_pdf_report_continues_when_recovered_jpeg_is_missing(tmp_path):
    import hashlib

    output = tmp_path / "missing_thumbnail_report.pdf"

    case_data = {
        "case_number": "SN-THUMB-002",
        "investigator": "Test Investigator",
        "organization": "Saboot Netra",
        "report_date": "2026-12-30",
        "examiner_name": "Test Examiner",
    }

    pdf_path, digest = build_case_report(
        case_data=case_data,
        evidence_items=[],
        custody_blocks=[],
        output_path=output,
        recovered_jpeg_path=tmp_path / "does_not_exist.jpg",
    )

    pdf_bytes = output.read_bytes()

    assert pdf_bytes.startswith(b"%PDF")
    assert b"/Subtype /Image" not in pdf_bytes
    assert len(digest) == 64
    assert digest == hashlib.sha256(pdf_bytes).hexdigest()
