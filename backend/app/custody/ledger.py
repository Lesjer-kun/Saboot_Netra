import hashlib
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.forensic_models import CustodyBlock, utc_now

# The first block of a case has no block before it, so it links to 64 zeros.
GENESIS_HASH = "0" * 64

# Two requests arriving together must not both build on the same last block.
append_lock = threading.Lock()


def compute_block_hash(previous_hash: str, timestamp: str, actor: str, action: str, payload: str) -> str:
    # Same order and no separators, exactly as frontend/src/utils/custody.js does it.
    text = f"{previous_hash}{timestamp}{actor}{action}{payload}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def append_block(db: Session, case_id: int, actor: str, action: str, payload: str) -> CustodyBlock:
    """Add the next block to a case's chain and commit it."""
    with append_lock:
        last = db.scalar(
            select(CustodyBlock)
            .where(CustodyBlock.case_id == case_id)
            .order_by(CustodyBlock.block_number.desc())
            .limit(1)
        )
        previous_hash = last.current_hash if last else GENESIS_HASH
        timestamp = utc_now()

        block = CustodyBlock(
            case_id=case_id,
            block_number=last.block_number + 1 if last else 0,
            previous_hash=previous_hash,
            current_hash=compute_block_hash(previous_hash, timestamp, actor, action, payload),
            timestamp=timestamp,
            actor_name=actor,
            action=action,
            payload=payload,
        )
        db.add(block)
        db.commit()
    return block


def get_chain(db: Session, case_id: int) -> list[CustodyBlock]:
    query = select(CustodyBlock).where(CustodyBlock.case_id == case_id).order_by(CustodyBlock.block_number)
    return list(db.scalars(query))


def broken(block_index: int, reason: str) -> dict:
    return {"valid": False, "broken_block_index": block_index, "reason": reason}


def verify_chain(db: Session, case_id: int) -> dict:
    """Walk the chain from the first block and report the first one that does not add up."""
    previous_hash = GENESIS_HASH
    for index, block in enumerate(get_chain(db, case_id)):
        # block_number is not part of the hash, so gaps have to be checked separately.
        if block.block_number != index:
            return broken(index, "block is missing or renumbered")
        if block.previous_hash != previous_hash:
            return broken(index, "previous_hash does not match prior block")

        recomputed = compute_block_hash(
            previous_hash, block.timestamp, block.actor_name, block.action, block.payload
        )
        if recomputed != block.current_hash:
            return broken(index, "payload changed: recomputed hash differs")
        previous_hash = block.current_hash

    return {"valid": True}
