
import hashlib

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api import reports_routes


def create_test_client(db_session):
    """Create an isolated app with a test database dependency."""
    app = FastAPI()

    # Simulates the /api prefix configured by the main application.
    app.include_router(
        reports_routes.router,
        prefix="/api",
    )

    app.dependency_overrides[
        reports_routes.get_report_db
    ] = lambda: db_session

    return TestClient(app)


def test_report_endpoint_returns_pdf_and_sha256(
    tmp_path, monkeypatch
):
    pdf_content = b"%PDF-1.4\nSaboot Netra test report"
    pdf_path = tmp_path / "SN-2026-001_Section65B.pdf"
    pdf_path.write_bytes(pdf_content)

    expected_hash = hashlib.sha256(pdf_content).hexdigest()
    fake_db = object()
    captured = {}

    def fake_generate_case_report(db, case_id):
        captured["db"] = db
        captured["case_id"] = case_id
        return str(pdf_path), expected_hash

    monkeypatch.setattr(
        reports_routes.report_service,
        "generate_case_report",
        fake_generate_case_report,
    )

    client = create_test_client(fake_db)

    response = client.post("/api/cases/12/report")

    assert response.status_code == 200
    assert response.content == pdf_content
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-report-sha256"] == expected_hash
    assert "SN-2026-001_Section65B.pdf" in (
        response.headers["content-disposition"]
    )

    assert captured["db"] is fake_db
    assert captured["case_id"] == 12


def test_report_endpoint_returns_404_for_missing_case(
    monkeypatch,
):
    def fake_generate_case_report(db, case_id):
        raise LookupError(f"Case {case_id} was not found.")

    monkeypatch.setattr(
        reports_routes.report_service,
        "generate_case_report",
        fake_generate_case_report,
    )

    client = create_test_client(object())

    response = client.post("/api/cases/999/report")

    assert response.status_code == 404
    assert response.json()["detail"] == "Case 999 was not found."


def test_report_endpoint_rejects_missing_pdf_file(
    tmp_path, monkeypatch
):
    missing_pdf = tmp_path / "missing_Section65B.pdf"
    expected_hash = "a" * 64

    def fake_generate_case_report(db, case_id):
        return str(missing_pdf), expected_hash

    monkeypatch.setattr(
        reports_routes.report_service,
        "generate_case_report",
        fake_generate_case_report,
    )

    client = create_test_client(object())

    response = client.post("/api/cases/12/report")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "The generated report file could not be found."
    )


def test_report_endpoint_rejects_invalid_sha256(
    tmp_path, monkeypatch
):
    pdf_path = tmp_path / "report.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\nTest")

    def fake_generate_case_report(db, case_id):
        return str(pdf_path), "invalid-hash"

    monkeypatch.setattr(
        reports_routes.report_service,
        "generate_case_report",
        fake_generate_case_report,
    )

    client = create_test_client(object())

    response = client.post("/api/cases/12/report")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "The generated report has an invalid SHA-256 digest."
    )
