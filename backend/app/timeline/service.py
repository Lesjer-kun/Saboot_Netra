
from backend.app.timeline.events import get_demo_timeline_events


# Fields used by the existing frontend TimelineView.jsx.
_CAMERA_FIELDS = (
    "camera_id",
    "channel_number",
    "name",
    "clock_offset_seconds",
    "resolution",
    "fps",
)


def build_timeline_response(camera_records):
    """
    Build the timeline response from camera records.

    Accepts SQLAlchemy Camera objects without requiring a database
    session or importing the application's database modules.

    Original event timestamps and camera offsets are preserved.
    The frontend calculates normalized timestamps using addSeconds().
    """
    if camera_records is None:
        camera_records = ()

    cameras = []

    for camera in camera_records:
        try:
            camera_data = {
                field: getattr(camera, field)
                for field in _CAMERA_FIELDS
            }
        except AttributeError as exc:
            raise ValueError(
                "Camera record is missing a required timeline field."
            ) from exc

        cameras.append(camera_data)

    # Provide a predictable camera order.
    cameras.sort(key=lambda item: item["camera_id"])

    camera_ids = {
        camera["camera_id"]
        for camera in cameras
    }

    events = get_demo_timeline_events(camera_ids=camera_ids)

    return {
        "cameras": cameras,
        "events": events,
    }
