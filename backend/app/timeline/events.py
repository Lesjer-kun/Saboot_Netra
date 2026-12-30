
from dataclasses import asdict, dataclass
from collections.abc import Iterable


@dataclass(frozen=True)
class TimelineEvent:
    """An immutable demo event associated with a CCTV camera."""

    event_id: int
    camera_id: int
    label: str
    original_timestamp: str
    type: str


# These six events are copied from the existing frontend mockData.js.
# Original OSD timestamps must never be modified.
_DEMO_EVENTS = (
    TimelineEvent(
        event_id=1,
        camera_id=1,
        label="Vehicle enters loading bay",
        original_timestamp="2026-09-13T22:31:10Z",
        type="Vehicle",
    ),
    TimelineEvent(
        event_id=2,
        camera_id=2,
        label="Person climbs gate",
        original_timestamp="2026-09-13T22:27:05Z",
        type="Person",
    ),
    TimelineEvent(
        event_id=3,
        camera_id=3,
        label="Same vehicle on street",
        original_timestamp="2026-09-13T23:29:40Z",
        type="Vehicle",
    ),
    TimelineEvent(
        event_id=4,
        camera_id=4,
        label="Motion in corridor",
        original_timestamp="2026-09-13T22:35:12Z",
        type="Motion",
    ),
    TimelineEvent(
        event_id=5,
        camera_id=1,
        label="Person carries box",
        original_timestamp="2026-09-13T22:38:51Z",
        type="Person",
    ),
    TimelineEvent(
        event_id=6,
        camera_id=3,
        label="Vehicle leaves",
        original_timestamp="2026-09-13T23:42:03Z",
        type="Vehicle",
    ),
)


def get_demo_timeline_events(
    camera_ids: Iterable[int] | None = None,
) -> list[dict]:
    """
    Return fixed timeline events, optionally filtered by camera IDs.

    Each returned dictionary is a fresh copy, so callers cannot
    accidentally modify the original event definitions.

    Args:
        camera_ids: Camera IDs to include. None returns all events.

    Returns:
        List of event dictionaries compatible with the frontend.
    """
    selected_ids = None if camera_ids is None else set(camera_ids)

    return [
        asdict(event)
        for event in _DEMO_EVENTS
        if selected_ids is None or event.camera_id in selected_ids
    ]
