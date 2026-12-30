import hashlib
from pathlib import Path

import pytest

from backend.app.recovery import carver



SOF_PAYLOAD = b"\x08\x00\x01\x00\x01\x01\x01\x11\x00"
SOS_PAYLOAD = b"\x01\x01\x00\x00\x3f\x00"


def make_segment(marker, payload=b""):
    length = len(payload) + 2

    return (
        bytes((0xFF, marker))
        + length.to_bytes(2, "big")
        + payload
    )


def make_baseline_jpeg(
    entropy=b"\x11\x22\x33",
    extra_segments=b"",
):
    return (
        b"\xff\xd8"
        + make_segment(0xC0, SOF_PAYLOAD)
        + extra_segments
        + make_segment(0xDA, SOS_PAYLOAD)
        + entropy
        + b"\xff\xd9"
    )


def make_progressive_jpeg():
    return (
        b"\xff\xd8"
        + make_segment(0xC2, SOF_PAYLOAD)
        + make_segment(0xDA, SOS_PAYLOAD)
        + b"\x21\xff\x00\x22\xff\xd0\x23"
        + make_segment(0xC4, b"\x00" * 17)
        + make_segment(0xDA, SOS_PAYLOAD)
        + b"\x31\xff\x01\x32"
        + b"\xff\xd9"
    )


@pytest.mark.parametrize(
    "signature,codec,confidence,status",
    [
        (b"\x00\x00\x00\x01\x67", "H.264 SPS", 0.9, "Recovered"),
        (b"\x00\x00\x00\x01\x68", "H.264 PPS", 0.8, "Partially Recoverable"),
        (b"\x00\x00\x00\x01\x65", "H.264 IDR", 0.6, "Partially Recoverable"),
        (b"\x00\x00\x00\x01\x40", "H.265 VPS", 0.8, "Partially Recoverable"),
        (b"DHAV", "DHAV", 1.0, "Recovered"),
        (b"ftyp", "MP4 ftyp", 0.9, "Recovered"),
    ],
)
def test_scan_finds_expected_signatures(
    tmp_path,
    signature,
    codec,
    confidence,
    status,
):
    source = tmp_path / "evidence.bin"
    source.write_bytes(b"HEADER" + signature + b"TRAILER")

    results = carver.scan_signatures(source)

    assert len(results) == 1

    record = results[0]

    assert record["record_id"] == 1
    assert record["cluster_offset"] == 6
    assert record["hex_signature"] == " ".join(
        f"{byte:02X}" for byte in signature
    )
    assert record["codec"] == codec
    assert record["confidence"] == confidence
    assert record["recovery_status"] == status
    assert record["recovered_path"] is None


@pytest.mark.parametrize(
    "signature",
    [
        b"\x00\x00\x00\x01\x67",
        b"\x00\x00\x00\x01\x68",
        b"\x00\x00\x00\x01\x65",
        b"\x00\x00\x00\x01\x40",
        b"DHAV",
        b"ftyp",
        b"\xff\xd8\xff",
    ],
)
def test_signatures_split_across_chunk_boundary(
    tmp_path,
    monkeypatch,
    signature,
):
    monkeypatch.setattr(carver, "CHUNK_SIZE", 8)

    source = tmp_path / "boundary.bin"
    source.write_bytes(b"A" * 7 + signature + b"Z")

    results = carver.scan_signatures(source)

    matches = [
        item
        for item in results
        if item["cluster_offset"] == 7
    ]

    assert len(matches) == 1


def test_overlapping_jpeg_signatures_are_detected(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        tmp_path / "recovered",
    )

    source = tmp_path / "overlapping.bin"
    source.write_bytes(b"\xff\xd8\xff\xd8\xff\xd9")

    results = carver.scan_signatures(source)

    offsets = [
        item["cluster_offset"]
        for item in results
    ]

    assert offsets == [0, 2]


def test_complete_jpeg_is_extracted_and_hashed(
    tmp_path,
    monkeypatch,
):
    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    jpeg = make_baseline_jpeg()

    evidence = b"HEADER" + jpeg + b"TRAILER"
    source = tmp_path / "evidence.bin"
    source.write_bytes(evidence)

    original_hash = hashlib.sha256(evidence).hexdigest()

    results = carver.scan_signatures(source)

    assert len(results) == 1

    record = results[0]

    assert record["recovery_status"] == "Recovered"
    assert record["confidence"] == 1.0
    assert record["recovered_path"] is not None

    recovered_file = recovered_dir / Path(record["recovered_path"]).name

    assert recovered_file.exists()
    assert recovered_file.read_bytes() == jpeg

    assert hashlib.sha256(
        recovered_file.read_bytes()
    ).hexdigest() == hashlib.sha256(jpeg).hexdigest()

    # The original evidence must remain unchanged.
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash


def test_eoi_inside_app_segment_does_not_end_jpeg(
    tmp_path,
    monkeypatch,
):
    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    metadata = b"EXIF DATA\xff\xd9MORE METADATA"
    app1 = make_segment(0xE1, metadata)

    jpeg = make_baseline_jpeg(extra_segments=app1)

    source = tmp_path / "metadata.bin"
    source.write_bytes(jpeg)

    results = carver.scan_signatures(source)

    record = results[0]

    assert record["recovery_status"] == "Recovered"

    from pathlib import Path

    recovered_file = recovered_dir / Path(
        record["recovered_path"]
    ).name

    assert recovered_file.read_bytes() == jpeg


def test_progressive_jpeg_with_multiple_scans_is_extracted(
    tmp_path,
    monkeypatch,
):
    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    jpeg = make_progressive_jpeg()

    source = tmp_path / "progressive.bin"
    source.write_bytes(jpeg)

    results = carver.scan_signatures(source)

    assert len(results) == 1
    assert results[0]["recovery_status"] == "Recovered"

    from pathlib import Path

    recovered_file = recovered_dir / Path(
        results[0]["recovered_path"]
    ).name

    assert recovered_file.read_bytes() == jpeg


def test_eoi_split_across_cursor_reads_is_detected(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(carver, "CHUNK_SIZE", 8)

    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    jpeg = make_baseline_jpeg(entropy=b"abcdefg")

    source = tmp_path / "split_eoi.bin"
    source.write_bytes(jpeg)

    results = carver.scan_signatures(source)

    assert results[0]["recovery_status"] == "Recovered"


def test_truncated_jpeg_is_not_recovered(
    tmp_path,
    monkeypatch,
):
    recovered_dir = tmp_path / "recovered"

    monkeypatch.setattr(
        carver,
        "RECOVERED_DIR",
        recovered_dir,
    )

    jpeg = make_baseline_jpeg()[:-2]

    source = tmp_path / "truncated.bin"
    source.write_bytes(jpeg)

    results = carver.scan_signatures(source)

    assert len(results) == 1
    assert results[0]["recovery_status"] == "Corrupted Block"
    assert results[0]["recovered_path"] is None
    assert not recovered_dir.exists()


def test_missing_file_raises_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        carver.scan_signatures(tmp_path / "missing.bin")


def test_directory_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        carver.scan_signatures(tmp_path)


def test_negative_max_hits_is_rejected(tmp_path):
    source = tmp_path / "evidence.bin"
    source.write_bytes(b"DHAV")

    with pytest.raises(ValueError):
        carver.scan_signatures(source, max_hits=-1)


def test_non_integer_max_hits_is_rejected(tmp_path):
    source = tmp_path / "evidence.bin"
    source.write_bytes(b"DHAV")

    with pytest.raises(TypeError):
        carver.scan_signatures(source, max_hits=True)


def test_max_hits_limits_results_and_record_ids(tmp_path):
    source = tmp_path / "multiple.bin"
    source.write_bytes(b"DHAV|ftyp|DHAV")

    results = carver.scan_signatures(source)

    assert len(results) == 3
    assert [item["record_id"] for item in results] == [1, 2, 3]

    limited = carver.scan_signatures(source, max_hits=2)

    assert len(limited) == 2
    assert [item["record_id"] for item in limited] == [1, 2]

    assert carver.scan_signatures(source, max_hits=0) == []


def test_empty_file_returns_no_results(tmp_path):
    source = tmp_path / "empty.bin"
    source.write_bytes(b"")

    assert carver.scan_signatures(source) == []