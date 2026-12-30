from sqlalchemy import select

from backend.app.custody.ledger import append_block
from backend.app.database.session import SessionLocal
from backend.app.models.forensic_models import Camera, Case


TIMELINE_EVENTS = [
    {
        "event_id": 1,
        "camera_id": 1,
        "label": "Vehicle enters loading bay",
        "original_timestamp": "2026-09-13T22:31:10Z",
        "type": "Vehicle",
    },
    {
        "event_id": 2,
        "camera_id": 2,
        "label": "Person climbs gate",
        "original_timestamp": "2026-09-13T22:27:05Z",
        "type": "Person",
    },
    {
        "event_id": 3,
        "camera_id": 3,
        "label": "Same vehicle on street",
        "original_timestamp": "2026-09-13T23:29:40Z",
        "type": "Vehicle",
    },
    {
        "event_id": 4,
        "camera_id": 4,
        "label": "Motion in corridor",
        "original_timestamp": "2026-09-13T22:35:12Z",
        "type": "Motion",
    },
    {
        "event_id": 5,
        "camera_id": 1,
        "label": "Person carries box",
        "original_timestamp": "2026-09-13T22:38:51Z",
        "type": "Person",
    },
    {
        "event_id": 6,
        "camera_id": 3,
        "label": "Vehicle leaves",
        "original_timestamp": "2026-09-13T23:42:03Z",
        "type": "Vehicle",
    },
]


def seed_demo_data():
    """Insert one sample case and four cameras if the database is empty."""

    with SessionLocal() as db:
        if db.scalar(select(Case.case_id).limit(1)) is not None:
            return

        case = Case(
            case_number="FIR/2026/0412",
            name="Warehouse Burglary \u2014 Sector 12",
            investigator_name="Insp. R. Verma",
            organization="State FSL Bhopal",
            priority="HIGH",
            status="ACTIVE",
            created_at="2026-09-14T09:12:00Z",
            cameras=[
                Camera(
                    channel_number=1,
                    name="CAM-01 Loading Bay",
                    clock_offset_seconds=0,
                    resolution="1920x1080",
                    fps=25,
                ),
                Camera(
                    channel_number=2,
                    name="CAM-02 Gate East",
                    clock_offset_seconds=330,
                    resolution="1920x1080",
                    fps=25,
                ),
                Camera(
                    channel_number=1,
                    name="CAM-03 Street View",
                    clock_offset_seconds=-3600,
                    resolution="1280x720",
                    fps=15,
                ),
                Camera(
                    channel_number=4,
                    name="CAM-04 Office Corridor",
                    clock_offset_seconds=45,
                    resolution="1280x720",
                    fps=15,
                ),
            ],
        )

        db.add(case)
        db.commit()
        append_block(
            db,
            case.case_id,
            "SYSTEM",
            "CASE_CREATED",
            case.case_number,
        )
