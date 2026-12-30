import hashlib
import os
import shutil
import stat
from pathlib import Path

from backend.app.models.forensic_models import Evidence, utc_now

# Files are read 64 KB at a time so a 2 GB disk image does not load into RAM.
CHUNK_SIZE = 64 * 1024


def compute_hashes(path: str) -> tuple[str, str]:
    """Return (sha256_hex, md5_hex) of the file."""
    sha256 = hashlib.sha256()
    md5 = hashlib.md5()
    with open(path, "rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            sha256.update(chunk)
            md5.update(chunk)
    return sha256.hexdigest(), md5.hexdigest()


def matches_baseline(evidence: Evidence, hashes: tuple[str, str]) -> bool:
    return hashes == (evidence.hash_sha256, evidence.hash_md5)


def find_first_difference(original_path: str, copy_path: str) -> int | None:
    """Return the position of the first byte that differs, or None if the files are identical."""
    position = 0
    with open(original_path, "rb") as original, open(copy_path, "rb") as copy:
        while True:
            first = original.read(CHUNK_SIZE)
            second = copy.read(CHUNK_SIZE)
            if first != second:
                break
            if not first:
                return None
            position += len(first)

    for index, (a, b) in enumerate(zip(first, second)):
        if a != b:
            return position + index
    # Every shared byte matches, so one file is simply longer than the other.
    return position + min(len(first), len(second))


def verify_file_integrity(evidence: Evidence) -> dict:
    """Re-hash both files from disk and compare them with the hashes stored at ingestion."""
    original_hashes = compute_hashes(evidence.original_path)
    copy_hashes = compute_hashes(evidence.forensic_copy_path)

    original_intact = matches_baseline(evidence, original_hashes)
    is_valid = original_intact and matches_baseline(evidence, copy_hashes)

    result = {
        "is_valid": is_valid,
        "tamper_detected": not is_valid,
        "original_intact": original_intact,
        "sha256_disk": copy_hashes[0],
        "md5_disk": copy_hashes[1],
        "checked_at": utc_now(),
    }

    offset = find_first_difference(evidence.original_path, evidence.forensic_copy_path)
    if offset is not None:
        result["first_mutated_offset"] = f"0x{offset:08X}"
    return result


def restore_copy(original_path: str, copy_path: str):
    """Overwrite the working copy with the original. The original is only read."""
    copy = Path(copy_path)
    copy.parent.mkdir(parents=True, exist_ok=True)
    if copy.exists():
        os.chmod(copy, stat.S_IREAD | stat.S_IWRITE)
    # copyfile copies the bytes only, so the copy does not inherit the read-only lock.
    shutil.copyfile(original_path, copy)


def simulate_tamper(copy_path: str):
    """Flip one bit of one byte in the middle of the working copy."""
    middle = os.path.getsize(copy_path) // 2
    with open(copy_path, "r+b") as file:
        file.seek(middle)
        byte = file.read(1)[0]
        file.seek(middle)
        file.write(bytes([byte ^ 0x01]))
