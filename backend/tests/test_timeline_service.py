
from types import SimpleNamespace

from backend.app.timeline.service import build_timeline_response


def make_camera(camera_id, offset=0):
    return SimpleNamespace(
        camera_id=camera_id,
        channel_number=camera_id,
        name=f"CAM-{camera_id}",
        clock_offset_seconds=offset,
        resolution="1920x1080",
        fps=25,
    )


def test_builds_frontend_compatible_timeline_response():
    cameras = [
        make_camera(4, 45),
        make_camera(2, 330),
        make_camera(1, 0),
        make_camera(3, -3600),
    ]

    result = build_timeline_response(cameras)

    assert list(result.keys()) == ["cameras", "events"]

    assert len(result["cameras"]) == 4
    assert len(result["events"]) == 6

    assert [
        camera["camera_id"] for camera in result["cameras"]
    ] == [1, 2, 3, 4]

    assert [
        event["event_id"] for event in result["events"]
    ] == [1, 2, 3, 4, 5, 6]


def test_only_events_for_existing_cameras_are_returned():
    cameras = [
        make_camera(2, 330),
        make_camera(4, 45),
    ]

    result = build_timeline_response(cameras)

    assert [
        event["event_id"] for event in result["events"]
    ] == [2, 4]

    assert all(
        event["camera_id"] in [2, 4]
        for event in result["events"]
    )


def test_camera_offsets_are_preserved():
    cameras = [
        make_camera(1, 0),
        make_camera(2, 330),
        make_camera(3, -3600),
        make_camera(4, 45),
    ]

    result = build_timeline_response(cameras)

    offsets = {
        camera["camera_id"]: camera["clock_offset_seconds"]
        for camera in result["cameras"]
    }

    assert offsets == {
        1: 0,
        2: 330,
        3: -3600,
        4: 45,
    }


def test_empty_camera_list_returns_empty_timeline():
    result = build_timeline_response([])

    assert result == {
        "cameras": [],
        "events": [],
    }


def test_original_event_timestamps_remain_unchanged():
    cameras = [make_camera(1, 330)]

    result = build_timeline_response(cameras)

    first_event = result["events"][0]

    assert first_event["original_timestamp"] == (
        "2026-09-13T22:31:10Z"
    )

    # The backend response preserves the original timestamp.
    # Normalization is calculated separately.
    assert "normalized_timestamp" not in first_event
