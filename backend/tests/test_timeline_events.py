
from backend.app.timeline.events import get_demo_timeline_events


def test_returns_all_six_fixed_events():
    events = get_demo_timeline_events()

    assert len(events) == 6

    assert [event["event_id"] for event in events] == [
        1, 2, 3, 4, 5, 6
    ]


def test_event_camera_associations_are_correct():
    events = get_demo_timeline_events()

    camera_associations = {
        event["event_id"]: event["camera_id"]
        for event in events
    }

    assert camera_associations == {
        1: 1,
        2: 2,
        3: 3,
        4: 4,
        5: 1,
        6: 3,
    }


def test_camera_filter_returns_only_matching_events():
    events = get_demo_timeline_events(camera_ids=[1, 3])

    assert [event["event_id"] for event in events] == [
        1, 3, 5, 6
    ]


def test_empty_camera_filter_returns_no_events():
    assert get_demo_timeline_events(camera_ids=[]) == []


def test_events_use_fresh_dictionaries():
    first_result = get_demo_timeline_events()
    first_result[0]["label"] = "Modified test label"

    second_result = get_demo_timeline_events()

    assert second_result[0]["label"] == "Vehicle enters loading bay"


def test_original_demo_timestamps_match_frontend():
    events = get_demo_timeline_events()

    assert events[0]["original_timestamp"] == "2026-09-13T22:31:10Z"
    assert events[1]["original_timestamp"] == "2026-09-13T22:27:05Z"
    assert events[2]["original_timestamp"] == "2026-09-13T23:29:40Z"
    assert events[3]["original_timestamp"] == "2026-09-13T22:35:12Z"
    assert events[4]["original_timestamp"] == "2026-09-13T22:38:51Z"
    assert events[5]["original_timestamp"] == "2026-09-13T23:42:03Z"
