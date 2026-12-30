# Each entry: (signature bytes, vendor, filesystem, offset where the signature must start).
# offset None means "anywhere in the header".
SIGNATURES = [
    (b"HIK", "Hikvision", "HIK-FS", None),
    (b"DAHUA", "Dahua", "DHFS", None),
    (b"DHAV", "Dahua", "DHFS", None),
    (b"CPPLUS", "CP Plus", "CPFS", None),
    (b"MATRIX", "Matrix", "SafeFS", None),
    (b"ftyp", "Generic", "ISO-BMFF", 4),
]

HEADER_SIZE = 64

# Served by GET /api/adapters. Same fields and values as mockAdapters in frontend/src/services/mockData.js.
ADAPTERS = [
    {
        "id": "hikvision",
        "vendor": "Hikvision",
        "filesystem": "HIK-FS",
        "magic": '48 49 4B ("HIK")',
        "details": "2 MB allocation units, .dav headers, embedded OSD metadata",
        "codecs": "H.264 / H.265",
    },
    {
        "id": "dahua",
        "vendor": "Dahua",
        "filesystem": "DHFS 4.0",
        "magic": '44 41 48 55 41 ("DAHUA") · 44 48 41 56 ("DHAV")',
        "details": "Circular ring-buffer, interleaved audio, DHAV packets",
        "codecs": "H.264 / H.265",
    },
    {
        "id": "cpplus",
        "vendor": "CP Plus",
        "filesystem": "CPFS",
        "magic": '43 50 50 4C 55 53 ("CPPLUS")',
        "details": "Orange-series PTS timecodes, FAT32 hybrid layout",
        "codecs": "H.264",
    },
    {
        "id": "matrix",
        "vendor": "Matrix SATATYA",
        "filesystem": "SafeFS",
        "magic": '4D 41 54 52 49 58 ("MATRIX")',
        "details": "Enterprise partition tables, multi-channel streams",
        "codecs": "H.264 / MJPEG",
    },
    {
        "id": "generic",
        "vendor": "Generic",
        "filesystem": "ISO-BMFF / AVI / MKV",
        "magic": '66 74 79 70 ("ftyp") @ offset 4',
        "details": "Universal fallback container parser",
        "codecs": "H.264 / H.265 / MJPEG",
    },
]


def identify_vendor(header_bytes: bytes) -> dict:
    """Look for a known vendor signature in the first 64 bytes of a file."""
    header = header_bytes[:HEADER_SIZE]
    for signature, vendor, filesystem, offset in SIGNATURES:
        if offset is None:
            found_at = header.find(signature)
        else:
            found_at = offset if header[offset:offset + len(signature)] == signature else -1
        if found_at != -1:
            return {
                "vendor": vendor,
                "filesystem": filesystem,
                "signature": signature.decode("ascii"),
                "offset": found_at,
            }
    return {"vendor": "Generic", "filesystem": "Unknown", "signature": None, "offset": None}
