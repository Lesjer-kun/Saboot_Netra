from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api import recovery_routes


def create_test_client():
    app = FastAPI()

    app.include_router(
        recovery_routes.router,
        prefix="/api",
    )

    return TestClient(app)


def test_carve_endpoint_returns_fragments():
    client = create_test_client()

    response = client.post(
        "/api/recovery/carve",
        files={
            "file": (
                "evidence.bin",
                b"HEADER-DHAV-TRAILER",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 200

    fragments = response.json()["fragments"]

    assert len(fragments) == 1
    assert fragments[0]["cluster_offset"] == 7
    assert fragments[0]["codec"] == "DHAV"
    assert fragments[0]["confidence"] == 1.0


def test_temporary_upload_is_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(
        recovery_routes.tempfile,
        "tempdir",
        str(tmp_path),
    )

    client = create_test_client()

    response = client.post(
        "/api/recovery/carve",
        files={
            "file": (
                "evidence.bin",
                b"DHAV",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 200
    assert list(tmp_path.iterdir()) == []


def test_jpeg_can_be_recovered_and_downloaded(
    tmp_path,
    monkeypatch,
):
    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        recovery_routes.carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    jpeg = (
        b"\xff\xd8"
        b"\xff\xda\x00\x02"
        b"scan-data"
        b"\xff\xd9"
    )

    client = create_test_client()

    response = client.post(
        "/api/recovery/carve",
        files={
            "file": (
                "evidence.bin",
                jpeg,
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 200

    fragment = response.json()["fragments"][0]

    assert fragment["recovery_status"] == "Recovered"

    filename = Path(fragment["recovered_path"]).name

    download = client.get(
        f"/api/recovery/download/{filename}"
    )

    assert download.status_code == 200
    assert download.content == jpeg
    assert download.headers["content-type"] == "image/jpeg"


def test_download_rejects_invalid_filename():
    client = create_test_client()

    response = client.get(
        "/api/recovery/download/secret.txt"
    )

    assert response.status_code == 404


def test_download_rejects_missing_fragment(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        recovery_routes.carver,
        "RECOVERED_DIR",
        tmp_path / "recovered",
    )

    client = create_test_client()

    filename = "jpeg_100_" + "a" * 64 + ".jpg"

    response = client.get(
        f"/api/recovery/download/{filename}"
    )

    assert response.status_code == 404