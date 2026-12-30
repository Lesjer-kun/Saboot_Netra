from sqlalchemy import select

from backend.app.custody.ledger import append_block
from backend.app.database.session import SessionLocal
from backend.app.models.forensic_models import Camera, Case


def seed_demo_data():
    """Add one sample case with four cameras, but only if there are no cases at all.

    The values match case 1 and its cameras in frontend/src/services/mockData.js.
    """
    with SessionLocal() as db:
        if db.scalar(select(Case.case_id).limit(1)) is not None:
            return

        case = Case(
            case_number="FIR/2026/0412",
            name="Warehouse Burglary — Sector 12",
            investigator_name="Insp. R. Verma",
            organization="State FSL Bhopal",
            priority="HIGH",
            status="ACTIVE",
            created_at="2026-09-14T09:12:00Z",
            cameras=[
                Camera(channel_number=1, name="CAM-01 Loading Bay", clock_offset_seconds=0, resolution="1920x1080", fps=25),
                Camera(channel_number=2, name="CAM-02 Gate East", clock_offset_seconds=330, resolution="1920x1080", fps=25),
                Camera(channel_number=1, name="CAM-03 Street View", clock_offset_seconds=-3600, resolution="1280x720", fps=15),
                Camera(channel_number=4, name="CAM-04 Office Corridor", clock_offset_seconds=45, resolution="1280x720", fps=15),
            ],
        )
        db.add(case)
        db.commit()  # one commit: the case and cameras are saved together or not at all
        append_block(db, case.case_id, "SYSTEM", "CASE_CREATED", case.case_number)
