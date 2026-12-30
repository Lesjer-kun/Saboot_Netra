
import pytest

from backend.app.timeline.normalization import (
    normalize_timestamp,
    normalize_timeline_event,
)


def test_positive_clock_offset():
    result = normalize_timestamp(
        "2026-09-13T22:27:05Z",
        330,
    )

    assert result == "2026-09-13T22:32:35Z"


def test_negative_clock_offset():
    result = normalize_timestamp(
        "2026-09-13T23:29:40Z",
        -3600,
    )

    assert result == "2026-09-13T22:29:40Z"


def test_zero_clock_offset():
    original = "2026-09-13T22:31:10Z"

    assert normalize_timestamp(original, 0) == original


def test_offset_crosses_midnight():
    result = normalize_timestamp(
        "2026-09-13T23:58:00Z",
        300,
    )

    assert result == "2026-09-14T00:03:00Z"


def test_negative_offset_crosses_previous_day():
    result = normalize_timestamp(
        "2026-09-14T00:15:00Z",
        -1800,
    )

    assert result == "2026-09-13T23:45:00Z"


def test_timezone_offset_is_converted_to_utc():
    result = normalize_timestamp(
        "2026-09-14T04:00:00+05:30",
        330,
    )

    assert result == "2026-09-13T22:35:30Z"


def test_original_timestamp_is_not_modified():
    event = {
        "event_id": 2,
        "camera_id": 2,
        "label": "Person climbs gate",
        "original_timestamp": "2026-09-13T22:27:05Z",
        "type": "Person",
    }

    original_timestamp = event["original_timestamp"]

    result = normalize_timeline_event(event, 330)

    assert event["original_timestamp"] == original_timestamp
    assert result["original_timestamp"] == original_timestamp
    assert result["normalized_timestamp"] == "2026-09-13T22:32:35Z"


def test_normalization_does_not_change_input_dictionary():
    event = {
        "event_id": 1,
        "original_timestamp": "2026-09-13T22:31:10Z",
    }

    normalized = normalize_timeline_event(event, 45)

    assert "normalized_timestamp" not in event
    assert "normalized_timestamp" in normalized


def test_rejects_timezone_naive_timestamp():
    with pytest.raises(ValueError, match="timezone information"):
        normalize_timestamp("2026-09-13T22:31:10", 330)


def test_rejects_invalid_timestamp():
    with pytest.raises(ValueError, match="valid ISO 8601"):
        normalize_timestamp("not-a-timestamp", 330)


def test_rejects_empty_timestamp():
    with pytest.raises(ValueError, match="non-empty string"):
        normalize_timestamp("", 330)


@pytest.mark.parametrize("offset", [330.5, "330", True])
def test_rejects_non_integer_clock_offset(offset):
    with pytest.raises(TypeError, match="must be an integer"):
        normalize_timestamp("2026-09-13T22:31:10Z", offset)


def test_rejects_event_without_original_timestamp():
    with pytest.raises(ValueError, match="missing original_timestamp"):
        normalize_timeline_event({"event_id": 1}, 330)
