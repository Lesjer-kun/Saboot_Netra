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


_STANDALONE_MARKERS = (
    {0x01, 0xD8}
    | set(range(0xD0, 0xD8))
)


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
    jpeg_cache = {}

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
                jpeg_cache=jpeg_cache,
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
    jpeg_cache: dict,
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
                jpeg_cache,
            )
        )


def _build_record(
    handle,
    file_size: int,
    offset: int,
    signature: bytes,
    jpeg_cache: dict,
) -> dict:
    codec, confidence = _CATALOG[signature]

    recovered_path = None

    if signature == b"\xff\xd8\xff":
        if offset not in jpeg_cache:
            end = _find_jpeg_end(
                handle,
                offset,
                file_size,
            )

            if end is not None:
                recovered_path = _write_recovered_jpeg(
                    handle,
                    offset,
                    end,
                )

            jpeg_cache[offset] = (end, recovered_path)

        _, recovered_path = jpeg_cache[offset]

        # JPEG status depends on actual extraction, not its SOI score.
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


class _Cursor:
    """Buffered reader for a bounded section of the evidence file."""

    def __init__(self, handle, position: int, limit: int):
        self.handle = handle
        self.pos = position
        self.limit = limit
        self.buffer = b""
        self.buffer_start = position

    def read_u8(self) -> int | None:
        if self.pos >= self.limit:
            return None

        buffer_end = self.buffer_start + len(self.buffer)

        if not (
            self.buffer_start <= self.pos < buffer_end
        ):
            self.handle.seek(self.pos)

            count = min(
                CHUNK_SIZE,
                self.limit - self.pos,
            )

            self.buffer = self.handle.read(count)
            self.buffer_start = self.pos

            if not self.buffer:
                return None

        value = self.buffer[self.pos - self.buffer_start]
        self.pos += 1

        return value

    def read_exact(self, count: int) -> bytes | None:
        result = bytearray()

        for _ in range(count):
            value = self.read_u8()

            if value is None:
                return None

            result.append(value)

        return bytes(result)

    def skip(self, count: int) -> bool:
        if count < 0 or self.pos + count > self.limit:
            return False

        self.pos += count
        return True


def _read_marker(cursor: _Cursor) -> int | None:
    """Read an FF-prefixed JPEG marker, allowing repeated FF fill bytes."""

    saw_ff = False

    while True:
        value = cursor.read_u8()

        if value is None:
            return None

        if value == 0xFF:
            saw_ff = True
            continue

        if not saw_ff:
            return None

        return value


def _skip_length(cursor: _Cursor) -> bool:
    """Skip a JPEG segment whose cursor points at its length field."""

    raw = cursor.read_exact(2)

    if raw is None:
        return False

    length = int.from_bytes(raw, "big")

    if length < 2:
        return False

    return cursor.skip(length - 2)


def _next_marker_after_entropy(
    cursor: _Cursor,
) -> int | None:
    """Find the next JPEG marker after an entropy-coded scan."""

    while True:
        value = cursor.read_u8()

        if value is None:
            return None

        if value != 0xFF:
            continue

        marker = cursor.read_u8()

        while marker == 0xFF:
            marker = cursor.read_u8()

        if marker is None:
            return None

        # Stuffed data, TEM and restart markers do not end the scan.
        if (
            marker == 0x00
            or marker == 0x01
            or 0xD0 <= marker <= 0xD7
        ):
            continue

        # DNL may occur inside an entropy-coded scan.
        if marker == 0xDC:
            if not _skip_length(cursor):
                return None
            continue

        return marker


def _find_jpeg_end(
    handle,
    start: int,
    file_size: int,
) -> int | None:
    """Find the exclusive end offset of a structurally framed JPEG.

    Supports multiple scans in progressive JPEGs. APP and EXIF segments
    are skipped by declared length, preventing embedded thumbnail markers
    from prematurely terminating the enclosing image.
    """

    if start < 0 or start + 3 > file_size:
        return None

    cursor = _Cursor(
        handle,
        start + 2,
        file_size,
    )

    marker = _read_marker(cursor)

    while marker is not None:
        if marker == 0xD9:
            return cursor.pos

        if marker == 0x00:
            return None

        if marker == 0xDA:
            if not _skip_length(cursor):
                return None

            marker = _next_marker_after_entropy(cursor)
            continue

        if marker in _STANDALONE_MARKERS:
            marker = _read_marker(cursor)
            continue

        if not _skip_length(cursor):
            return None

        marker = _read_marker(cursor)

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