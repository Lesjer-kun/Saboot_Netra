"""Signature scanner and streaming JPEG extractor for Saboot Netra."""

from __future__ import annotations

import hashlib
import os
import re
import stat
import tempfile

from pathlib import Path


# One-megabyte reads keep memory usage independent of evidence-file size.
CHUNK_SIZE = 1024 * 1024

# The longest signature is five bytes.
SIGNATURE_OVERLAP = 4

# Exact signature alternatives specified in the implementation plan.
SIGNATURE_ALTERNATIVES = (
    rb"\x00\x00\x00\x01[\x67\x68\x65\x40]"
    rb"|DHAV|ftyp|\xff\xd8\xff"
)

# Positive lookahead also detects overlapping signatures.
SIGNATURE_RE = re.compile(
    rb"(?=(" + SIGNATURE_ALTERNATIVES + rb"))"
)


# Confidence values specified in the plan.
CONFIDENCE_JPEG = 1.0
CONFIDENCE_DHAV = 1.0
CONFIDENCE_H264_SPS = 0.9
CONFIDENCE_H264_IDR = 0.6

# These three scores are provisional because the plan does not specify them.
# They should be approved by the team before being presented as final.
CONFIDENCE_H264_PPS = 0.8
CONFIDENCE_H265_VPS = 0.8
CONFIDENCE_MP4_FTYP = 0.9


STATUS_RECOVERED = "Recovered"
STATUS_PARTIAL = "Partially Recoverable"
STATUS_CORRUPTED = "Corrupted Block"

_STATUS_RECOVERED_MIN = 0.9
_STATUS_PARTIAL_MIN = 0.6


_CATALOG = {
    b"\x00\x00\x00\x01\x67": (
        "H.264 SPS",
        CONFIDENCE_H264_SPS,
    ),
    b"\x00\x00\x00\x01\x68": (
        "H.264 PPS",
        CONFIDENCE_H264_PPS,
    ),
    b"\x00\x00\x00\x01\x65": (
        "H.264 IDR",
        CONFIDENCE_H264_IDR,
    ),
    b"\x00\x00\x00\x01\x40": (
        "H.265 VPS",
        CONFIDENCE_H265_VPS,
    ),
    b"DHAV": ("DHAV", CONFIDENCE_DHAV),
    b"ftyp": ("MP4 ftyp", CONFIDENCE_MP4_FTYP),
    b"\xff\xd8\xff": ("JPEG", CONFIDENCE_JPEG),
}


_PROJECT_ROOT = Path(__file__).resolve().parents[3]
RECOVERED_DIR = _PROJECT_ROOT / "storage" / "recovered"


def scan_signatures(
    path: str | Path,
    max_hits: int = 500,
) -> list[dict]:
    """Scan a regular file and return signatures ordered by byte offset.

    The evidence file is opened read-only. JPEG fragments are extracted
    only when a structurally valid EOI marker is found.
    """

    if isinstance(max_hits, bool) or not isinstance(max_hits, int):
        raise TypeError("max_hits must be an integer")

    if max_hits < 0:
        raise ValueError("max_hits must be >= 0")

    source = Path(path)
    _require_regular_file(source)

    if max_hits == 0:
        return []

    results = []
    seen_offsets = set()

    with source.open("rb") as handle:
        file_size = handle.seek(0, os.SEEK_END)

        if file_size == 0:
            return []

        handle.seek(0)

        offset = 0
        carry = b""

        while offset < file_size and len(results) < max_hits:
            handle.seek(offset)

            chunk = handle.read(
                min(CHUNK_SIZE, file_size - offset)
            )

            if not chunk:
                break

            if carry:
                buffer = carry + chunk
                base = offset - len(carry)
                overlap_len = len(carry)
            else:
                buffer = chunk
                base = offset
                overlap_len = 0

            _collect_hits(
                handle=handle,
                file_size=file_size,
                buffer=buffer,
                base=base,
                overlap_len=overlap_len,
                results=results,
                seen_offsets=seen_offsets,
                max_hits=max_hits,
            )

            offset += len(chunk)

            if offset >= file_size or len(results) >= max_hits:
                break

            carry = buffer[-SIGNATURE_OVERLAP:]

    results.sort(key=lambda item: item["cluster_offset"])

    for record_id, record in enumerate(results, start=1):
        record["record_id"] = record_id

    return results


def _require_regular_file(source: Path) -> None:
    """Reject missing files, directories and other non-regular files."""

    info = source.stat()

    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular file: {source}")


def _collect_hits(
    handle,
    file_size: int,
    buffer: bytes,
    base: int,
    overlap_len: int,
    results: list,
    seen_offsets: set,
    max_hits: int,
) -> None:
    for match in SIGNATURE_RE.finditer(buffer):
        if len(results) >= max_hits:
            return

        signature = match.group(1)
        relative = match.start()

        # A complete signature inside the previous tail was already found.
        if relative + len(signature) <= overlap_len:
            continue

        absolute = base + relative

        if absolute in seen_offsets:
            continue

        seen_offsets.add(absolute)

        results.append(
            _build_record(
                handle,
                file_size,
                absolute,
                signature,
            )
        )


def _build_record(
    handle,
    file_size: int,
    offset: int,
    signature: bytes,
) -> dict:
    codec, confidence = _CATALOG[signature]
    recovered_path = None

    if signature == b"\xff\xd8\xff":
        end = _find_jpeg_end(handle, offset, file_size)

        if end is not None:
            recovered_path = _write_recovered_jpeg(
                handle,
                offset,
                end,
            )

        status = (
            STATUS_RECOVERED
            if recovered_path is not None
            else STATUS_CORRUPTED
        )
    else:
        status = _status_for_confidence(confidence)

    return {
        "record_id": 0,
        "cluster_offset": offset,
        "hex_signature": " ".join(
            f"{byte:02X}" for byte in signature
        ),
        "codec": codec,
        "confidence": confidence,
        "recovery_status": status,
        "recovered_path": recovered_path,
    }

def _status_for_confidence(confidence: float) -> str:
    if confidence >= _STATUS_RECOVERED_MIN:
        return STATUS_RECOVERED

    if confidence >= _STATUS_PARTIAL_MIN:
        return STATUS_PARTIAL

    return STATUS_CORRUPTED


def _find_jpeg_end(
    handle,
    start: int,
    file_size: int,
) -> int | None:
    """Find the first JPEG end marker using bounded reads."""

    handle.seek(start + 2)
    position = start + 2
    previous_byte = b""

    while position < file_size:
        chunk = handle.read(
            min(CHUNK_SIZE, file_size - position)
        )

        if not chunk:
            break

        data = previous_byte + chunk
        marker_position = data.find(b"\xff\xd9")

        if marker_position != -1:
            return (
                position
                - len(previous_byte)
                + marker_position
                + 2
            )

        previous_byte = chunk[-1:]
        position += len(chunk)

    return None


def _stream_copy(
    handle,
    start: int,
    end: int,
    output,
) -> str:
    """Copy a bounded file region while calculating its SHA-256."""

    remaining = end - start
    hasher = hashlib.sha256()

    handle.seek(start)

    while remaining:
        block = handle.read(
            min(CHUNK_SIZE, remaining)
        )

        if not block:
            raise OSError(
                "Evidence file ended before JPEG extraction completed."
            )

        output.write(block)
        hasher.update(block)
        remaining -= len(block)

    return hasher.hexdigest()


def _write_recovered_jpeg(
    handle,
    start: int,
    end: int,
) -> str:
    """Stream a complete JPEG into the recovered directory."""

    if end <= start:
        raise ValueError("Invalid JPEG range")

    RECOVERED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    descriptor, temporary_name = tempfile.mkstemp(
        prefix="jpeg_",
        suffix=".partial",
        dir=RECOVERED_DIR,
    )

    temporary_path = Path(temporary_name)

    try:
        with os.fdopen(descriptor, "wb") as output:
            descriptor = -1

            digest = _stream_copy(
                handle,
                start,
                end,
                output,
            )

        filename = f"jpeg_{start}_{digest}.jpg"

        os.replace(
            temporary_path,
            RECOVERED_DIR / filename,
        )

    except Exception:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass

        try:
            temporary_path.unlink(missing_ok=True)
        except OSError:
            pass

        raise

    return f"storage/recovered/{filename}"