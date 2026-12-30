
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api import routes


class FakeDB:
    def __init__(self, case=None, camera=None):
        self.case = case
        self.camera = camera

    def get(self, model, record_id):
        if model is routes.Case:
            return self.case

        if model is routes.Camera:
            if self.camera and self.camera.camera_id == record_id:
                return self.camera

        return None

    def refresh(self, record):
        pass


def make_camera(camera_id, offset=0):
    return SimpleNamespace(
        camera_id=camera_id,
        case_id=1,
        channel_number=camera_id,
        name=f"CAM-{camera_id}",
        clock_offset_seconds=offset,
        resolution="1920x1080",
        fps=25,
    )


def create_test_client(db):
    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.dependency_overrides[routes.get_db] = lambda: db
    return TestClient(app)


def test_timeline_returns_all_cameras_and_events():
    cameras = [
        make_camera(3, -3600),
        make_camera(1, 0),
        make_camera(4, 45),
        make_camera(2, 330),
    ]

    client = create_test_client(
        FakeDB(case=SimpleNamespace(cameras=cameras))
    )

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200

    data = response.json()

    assert list(data.keys()) == ["cameras", "events"]

    assert [camera["camera_id"] for camera in data["cameras"]] == [
        1, 2, 3, 4
    ]

    assert all(camera["case_id"] == 1 for camera in data["cameras"])

    assert {
        camera["camera_id"]: camera["clock_offset_seconds"]
        for camera in data["cameras"]
    } == {
        1: 0,
        2: 330,
        3: -3600,
        4: 45,
    }

    assert [event["event_id"] for event in data["events"]] == [
        1, 2, 3, 4, 5, 6
    ]

    expected_associations = {
        1: 1, 2: 2, 3: 3,
        4: 4, 5: 1, 6: 3,
    }

    actual_associations = {
        event["event_id"]: event["camera_id"]
        for event in data["events"]
    }

    assert actual_associations == expected_associations

    expected_timestamps = [
        "2026-09-13T22:31:10Z",
        "2026-09-13T22:27:05Z",
        "2026-09-13T23:29:40Z",
        "2026-09-13T22:35:12Z",
        "2026-09-13T22:38:51Z",
        "2026-09-13T23:42:03Z",
    ]

    assert [
        event["original_timestamp"]
        for event in data["events"]
    ] == expected_timestamps

    assert all(
        "normalized_timestamp" not in event
        for event in data["events"]
    )


def test_timeline_returns_404_for_missing_case():
    client = create_test_client(FakeDB())

    response = client.get("/api/cases/999/timeline")

    assert response.status_code == 404


def test_timeline_filters_events_by_available_cameras():
    case = SimpleNamespace(
        cameras=[
            make_camera(2, 330),
            make_camera(4, 45),
        ]
    )

    client = create_test_client(FakeDB(case=case))

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200

    events = response.json()["events"]

    assert [event["event_id"] for event in events] == [2, 4]


def test_timeline_handles_case_without_cameras():
    case = SimpleNamespace(cameras=[])

    client = create_test_client(FakeDB(case=case))

    response = client.get("/api/cases/1/timeline")

    assert response.status_code == 200
    assert response.json() == {
        "cameras": [],
        "events": [],
    }


def test_camera_offset_update_records_custody_entry(monkeypatch):
    camera = make_camera(2, 330)
    db = FakeDB(camera=camera)
    recorded = []

    def fake_append_block(db, case_id, actor, action, payload):
        recorded.append((case_id, actor, action, payload))

    monkeypatch.setattr(routes, "append_block", fake_append_block)

    client = create_test_client(db)

    response = client.patch(
        "/api/cameras/2/offset",
        json={"clock_offset_seconds": 600},
    )

    assert response.status_code == 200
    assert response.json()["clock_offset_seconds"] == 600

    assert recorded == [
        (
            1,
            "SYSTEM",
            "CLOCK_OFFSET_SET",
            "camera_id=2 camera_name=CAM-2 "
            "old_offset_seconds=330 new_offset_seconds=600",
        )
    ]


def test_unchanged_camera_offset_does_not_add_custody_entry(
    monkeypatch,
):
    camera = make_camera(2, 330)
    db = FakeDB(camera=camera)
    recorded = []

    monkeypatch.setattr(
        routes,
        "append_block",
        lambda *args: recorded.append(args),
    )

    client = create_test_client(db)

    response = client.patch(
        "/api/cameras/2/offset",
        json={"clock_offset_seconds": 330},
    )

    assert response.status_code == 200
    assert response.json()["clock_offset_seconds"] == 330
    assert recorded == []
