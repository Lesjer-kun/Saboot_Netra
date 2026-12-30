
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api import timeline_routes


class FakeCase:
    """Placeholder for the real SQLAlchemy Case model."""


class FakeDB:
    def __init__(self, case):
        self.case = case
        self.requested_model = None
        self.requested_id = None

    def get(self, model, case_id):
        self.requested_model = model
        self.requested_id = case_id
        return self.case


def make_camera(camera_id, offset=0):
    return SimpleNamespace(
        camera_id=camera_id,
        channel_number=camera_id,
        name=f"CAM-{camera_id}",
        clock_offset_seconds=offset,
        resolution="1920x1080",
        fps=25,
    )


def create_test_client(db):
    app = FastAPI()

    app.include_router(
        timeline_routes.router,
        prefix="/api",
    )

    app.dependency_overrides[
        timeline_routes.get_timeline_db
    ] = lambda: db

    return TestClient(app)


def test_timeline_endpoint_returns_camera_and_event_data(monkeypatch):
    cameras = [
        make_camera(1, 0),
        make_camera(2, 330),
        make_camera(3, -3600),
        make_camera(4, 45),
    ]

    case = SimpleNamespace(cameras=cameras)
    db = FakeDB(case)

    monkeypatch.setattr(
        timeline_routes,
        "_load_case_model",
        lambda: FakeCase,
    )

    client = create_test_client(db)

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200

    data = response.json()

    assert list(data.keys()) == ["cameras", "events"]
    assert len(data["cameras"]) == 4
    assert len(data["events"]) == 6

    assert data["cameras"][1]["clock_offset_seconds"] == 330
    assert data["cameras"][2]["clock_offset_seconds"] == -3600

    assert data["events"][1]["label"] == "Person climbs gate"

    assert db.requested_model is FakeCase
    assert db.requested_id == 1


def test_timeline_endpoint_returns_404_for_missing_case(monkeypatch):
    db = FakeDB(None)

    monkeypatch.setattr(
        timeline_routes,
        "_load_case_model",
        lambda: FakeCase,
    )

    client = create_test_client(db)

    response = client.get("/api/cases/999/timeline")

    assert response.status_code == 404
    assert response.json()["detail"] == "Case 999 was not found."


def test_timeline_endpoint_filters_events_by_available_cameras(
    monkeypatch,
):
    case = SimpleNamespace(
        cameras=[
            make_camera(2, 330),
            make_camera(4, 45),
        ]
    )

    db = FakeDB(case)

    monkeypatch.setattr(
        timeline_routes,
        "_load_case_model",
        lambda: FakeCase,
    )

    client = create_test_client(db)

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200

    events = response.json()["events"]

    assert [event["event_id"] for event in events] == [2, 4]


def test_timeline_endpoint_handles_case_without_cameras(monkeypatch):
    case = SimpleNamespace(cameras=[])

    db = FakeDB(case)

    monkeypatch.setattr(
        timeline_routes,
        "_load_case_model",
        lambda: FakeCase,
    )

    client = create_test_client(db)

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200
    assert response.json() == {
        "cameras": [],
        "events": [],
    }
