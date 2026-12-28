from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def utc_now() -> str:
    """The one timestamp format used everywhere, for example 2026-09-14T09:12:00Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# No relationship below cascades a delete. passive_deletes="all" also stops SQLAlchemy
# from blanking the child's link, so the database refuses to delete a record still in use.


class Case(Base):
    __tablename__ = "cases"

    case_id: Mapped[int] = mapped_column(primary_key=True)
    case_number: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    investigator_name: Mapped[str] = mapped_column(String)
    organization: Mapped[str] = mapped_column(String)
    priority: Mapped[str] = mapped_column(String, default="MEDIUM")
    status: Mapped[str] = mapped_column(String, default="ACTIVE")
    created_at: Mapped[str] = mapped_column(String, default=utc_now)

    cameras: Mapped[list["Camera"]] = relationship(back_populates="case", passive_deletes="all")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="case", passive_deletes="all")
    custody_blocks: Mapped[list["CustodyBlock"]] = relationship(
        back_populates="case", passive_deletes="all", order_by="CustodyBlock.block_number"
    )


class Camera(Base):
    __tablename__ = "cameras"

    camera_id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.case_id"))
    channel_number: Mapped[int]
    name: Mapped[str] = mapped_column(String)
    clock_offset_seconds: Mapped[int] = mapped_column(default=0)
    resolution: Mapped[str | None] = mapped_column(String)
    fps: Mapped[int | None]

    case: Mapped["Case"] = relationship(back_populates="cameras")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="camera", passive_deletes="all")


class Evidence(Base):
    __tablename__ = "evidence"

    evidence_id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.case_id"))
    camera_id: Mapped[int | None] = mapped_column(ForeignKey("cameras.camera_id"))
    filename: Mapped[str] = mapped_column(String)
    evidence_type: Mapped[str] = mapped_column(String)
    size_bytes: Mapped[int]
    vendor: Mapped[str] = mapped_column(String, default="Generic")
    hash_sha256: Mapped[str] = mapped_column(String(64))
    hash_md5: Mapped[str] = mapped_column(String(32))
    is_read_only: Mapped[bool] = mapped_column(default=False)  # set True once the file is locked
    original_path: Mapped[str] = mapped_column(String)
    forensic_copy_path: Mapped[str] = mapped_column(String)
    ingested_at: Mapped[str] = mapped_column(String, default=utc_now)

    case: Mapped["Case"] = relationship(back_populates="evidence")
    camera: Mapped["Camera | None"] = relationship(back_populates="evidence")


class CustodyBlock(Base):
    __tablename__ = "chain_of_custody"

    block_id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.case_id"))
    block_number: Mapped[int]
    previous_hash: Mapped[str] = mapped_column(String(64))
    current_hash: Mapped[str] = mapped_column(String(64))
    # No default: the ledger code must choose the time first, because it is part of the hash.
    timestamp: Mapped[str] = mapped_column(String)
    actor_name: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    payload: Mapped[str] = mapped_column(Text)

    case: Mapped["Case"] = relationship(back_populates="custody_blocks")
