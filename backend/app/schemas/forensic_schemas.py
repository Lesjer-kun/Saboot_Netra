from pydantic import BaseModel, ConfigDict


class CaseCreate(BaseModel):
    case_number: str
    name: str
    investigator_name: str
    organization: str
    priority: str


class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    case_id: int
    case_number: str
    name: str
    investigator_name: str
    organization: str
    priority: str
    status: str
    created_at: str


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    camera_id: int
    case_id: int
    channel_number: int
    name: str
    clock_offset_seconds: int
    resolution: str | None
    fps: int | None


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    evidence_id: int
    case_id: int
    camera_id: int | None
    filename: str
    evidence_type: str
    size_bytes: int
    vendor: str
    hash_sha256: str
    hash_md5: str
    is_read_only: bool
    original_path: str
    forensic_copy_path: str
    ingested_at: str


class CustodyBlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    block_number: int
    previous_hash: str
    current_hash: str
    timestamp: str
    actor_name: str
    action: str
    payload: str


class OffsetUpdate(BaseModel):
    clock_offset_seconds: int
