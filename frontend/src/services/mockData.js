/**
 * Demo data used whenever the FastAPI backend is unreachable.
 * Shapes mirror the SQLAlchemy models in TECHNICAL_DOCUMENTATION.md §6
 * (cases, devices, cameras, evidence, chain_of_custody, detections, recovery_records).
 */

export const mockCases = [
  { case_id: 1, name: "Warehouse Burglary — Sector 12", case_number: "FIR/2026/0412", investigator_name: "Insp. R. Verma", organization: "State FSL Bhopal", priority: "HIGH", status: "ACTIVE", created_at: "2026-09-14T09:12:00Z" },
  { case_id: 2, name: "Hit-and-Run — NH-46 Toll", case_number: "FIR/2026/0587", investigator_name: "SI A. Khan", organization: "Cyber Cell Indore", priority: "MEDIUM", status: "ACTIVE", created_at: "2026-09-20T15:40:00Z" },
  { case_id: 3, name: "ATM Vandalism — Civil Lines", case_number: "FIR/2026/0331", investigator_name: "Insp. P. Nair", organization: "State FSL Bhopal", priority: "LOW", status: "CLOSED", created_at: "2026-08-02T11:05:00Z" },
];

export const mockDevices = [
  { device_id: 1, case_id: 1, vendor: "Hikvision", model_name: "DS-7216HQHI", firmware_version: "V4.30.085", channels_count: 16, filesystem: "HIK-FS" },
  { device_id: 2, case_id: 1, vendor: "Dahua", model_name: "XVR5108HS", firmware_version: "V4.001", channels_count: 8, filesystem: "DHFS 4.0" },
];

export const mockCameras = [
  { camera_id: 1, device_id: 1, channel_number: 1, name: "CAM-01 Loading Bay", clock_offset_seconds: 0, resolution: "1920x1080", fps: 25 },
  { camera_id: 2, device_id: 1, channel_number: 2, name: "CAM-02 Gate East", clock_offset_seconds: 330, resolution: "1920x1080", fps: 25 },
  { camera_id: 3, device_id: 2, channel_number: 1, name: "CAM-03 Street View", clock_offset_seconds: -3600, resolution: "1280x720", fps: 15 },
  { camera_id: 4, device_id: 2, channel_number: 4, name: "CAM-04 Office Corridor", clock_offset_seconds: 45, resolution: "1280x720", fps: 15 },
];

export const mockEvidence = [
  { evidence_id: 1, case_id: 1, camera_id: 1, filename: "ch01_20260913_2230.dav", evidence_type: "video", size_bytes: 734003200, hash_sha256: "3f8e2a7c9d1b4e6f8a0c2d4e6f8a1b3c5d7e9f0a1b2c3d4e5f6a7b8c9d0e1f2a", hash_md5: "9e107d9d372bb6826bd81d3542a419d6", is_read_only: true, ingested_at: "2026-09-14T09:30:11Z", forensic_copy_path: "storage/evidence/forensic_copies/1/ch01_20260913_2230.dav" },
  { evidence_id: 2, case_id: 1, camera_id: 2, filename: "ch02_20260913_2230.mp4", evidence_type: "video", size_bytes: 512345678, hash_sha256: "a1c3e5f7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3", hash_md5: "d41d8cd98f00b204e9800998ecf8427e", is_read_only: true, ingested_at: "2026-09-14T09:41:02Z", forensic_copy_path: "storage/evidence/forensic_copies/1/ch02_20260913_2230.mp4" },
  { evidence_id: 3, case_id: 1, camera_id: 3, filename: "dvr_disk_image.img", evidence_type: "disk_image", size_bytes: 2147483648, hash_sha256: "0c2e4a6c8e0a2c4e6a8c0e2a4c6e8a0c2e4a6c8e0a2c4e6a8c0e2a4c6e8a0c2e", hash_md5: "c4ca4238a0b923820dcc509a6f75849b", is_read_only: true, ingested_at: "2026-09-14T10:05:47Z", forensic_copy_path: "storage/evidence/forensic_copies/1/dvr_disk_image.img" },
];

/** Original OSD timestamps burnt into each camera stream (never altered). */
export const mockTimelineEvents = [
  { event_id: 1, camera_id: 1, label: "Vehicle enters loading bay", original_timestamp: "2026-09-13T22:31:10Z", type: "Vehicle" },
  { event_id: 2, camera_id: 2, label: "Person climbs gate", original_timestamp: "2026-09-13T22:27:05Z", type: "Person" },
  { event_id: 3, camera_id: 3, label: "Same vehicle on street", original_timestamp: "2026-09-13T23:29:40Z", type: "Vehicle" },
  { event_id: 4, camera_id: 4, label: "Motion in corridor", original_timestamp: "2026-09-13T22:35:12Z", type: "Motion" },
  { event_id: 5, camera_id: 1, label: "Person carries box", original_timestamp: "2026-09-13T22:38:51Z", type: "Person" },
  { event_id: 6, camera_id: 3, label: "Vehicle leaves", original_timestamp: "2026-09-13T23:42:03Z", type: "Vehicle" },
];

/** AI detections. bbox values are normalized 0..1 so they fit any video size. */
export const mockDetections = [
  { detection_id: 1, evidence_id: 1, label: "Person", confidence: 0.93, bbox_x: 0.12, bbox_y: 0.35, bbox_w: 0.10, bbox_h: 0.40, timestamp_sec: 2.0 },
  { detection_id: 2, evidence_id: 1, label: "Vehicle", confidence: 0.88, bbox_x: 0.55, bbox_y: 0.45, bbox_w: 0.30, bbox_h: 0.30, timestamp_sec: 2.5 },
  { detection_id: 3, evidence_id: 1, label: "Face", confidence: 0.81, bbox_x: 0.15, bbox_y: 0.36, bbox_w: 0.04, bbox_h: 0.06, timestamp_sec: 3.0 },
  { detection_id: 4, evidence_id: 1, label: "Motion", confidence: 0.76, bbox_x: 0.40, bbox_y: 0.20, bbox_w: 0.25, bbox_h: 0.25, timestamp_sec: 6.0 },
  { detection_id: 5, evidence_id: 1, label: "Object", confidence: 0.72, bbox_x: 0.70, bbox_y: 0.70, bbox_w: 0.12, bbox_h: 0.15, timestamp_sec: 9.0 },
  { detection_id: 6, evidence_id: 1, label: "Person", confidence: 0.90, bbox_x: 0.60, bbox_y: 0.30, bbox_w: 0.10, bbox_h: 0.42, timestamp_sec: 12.0 },
];

export const mockRecoveryFragments = [
  { record_id: 1, cluster_offset: 0x0001b420, hex_signature: "00 00 00 01 67", codec: "H.264 SPS", estimated_duration_sec: 14.2, confidence: 0.92, recovery_status: "Recovered" },
  { record_id: 2, cluster_offset: 0x0004c800, hex_signature: "00 00 00 01 65", codec: "H.264 IDR", estimated_duration_sec: 8.7, confidence: 0.81, recovery_status: "Partially Recoverable" },
  { record_id: 3, cluster_offset: 0x0012f000, hex_signature: "44 48 41 56", codec: "DHAV", estimated_duration_sec: 21.5, confidence: 0.95, recovery_status: "Recovered" },
  { record_id: 4, cluster_offset: 0x003a1c00, hex_signature: "ff d8 ff e0", codec: "JPEG snapshot", estimated_duration_sec: 0, confidence: 0.99, recovery_status: "Recovered" },
  { record_id: 5, cluster_offset: 0x00a0e200, hex_signature: "00 00 00 01 40", codec: "H.265 VPS", estimated_duration_sec: 3.1, confidence: 0.41, recovery_status: "Corrupted Block" },
];

/** Plain custody events; LedgerView seals them into a hash chain with utils/custody.js */
export const mockLedgerEvents = [
  { timestamp: "2026-09-14T09:12:00Z", actor_name: "SYSTEM", action: "CASE_CREATED", payload: "FIR/2026/0412" },
  { timestamp: "2026-09-14T09:30:11Z", actor_name: "Insp. R. Verma", action: "EVIDENCE_INGESTED", payload: "ch01_20260913_2230.dav sha256=3f8e2a7c…" },
  { timestamp: "2026-09-14T09:30:12Z", actor_name: "SYSTEM", action: "HASH_BASELINE", payload: "SHA-256 + MD5 sealed" },
  { timestamp: "2026-09-14T10:22:40Z", actor_name: "Insp. R. Verma", action: "CLOCK_OFFSET_SET", payload: "camera=2 offset=+330s" },
  { timestamp: "2026-09-14T11:05:03Z", actor_name: "Analyst S. Rao", action: "VIDEO_CARVED", payload: "5 fragments from dvr_disk_image.img" },
  { timestamp: "2026-09-14T12:48:19Z", actor_name: "Insp. R. Verma", action: "REPORT_EXPORTED", payload: "Section 65B PDF" },
];

export const mockAdapters = [
  { id: "hikvision", vendor: "Hikvision", filesystem: "HIK-FS", magic: "48 49 4B (\"HIK\")", details: "2 MB allocation units, .dav headers, embedded OSD metadata", codecs: "H.264 / H.265" },
  { id: "dahua", vendor: "Dahua", filesystem: "DHFS 4.0", magic: "44 41 48 55 41 (\"DAHUA\") · 44 48 41 56 (\"DHAV\")", details: "Circular ring-buffer, interleaved audio, DHAV packets", codecs: "H.264 / H.265" },
  { id: "cpplus", vendor: "CP Plus", filesystem: "CPFS", magic: "43 50 50 4C 55 53 (\"CPPLUS\")", details: "Orange-series PTS timecodes, FAT32 hybrid layout", codecs: "H.264" },
  { id: "matrix", vendor: "Matrix SATATYA", filesystem: "SafeFS", magic: "4D 41 54 52 49 58 (\"MATRIX\")", details: "Enterprise partition tables, multi-channel streams", codecs: "H.264 / MJPEG" },
  { id: "generic", vendor: "Generic", filesystem: "ISO-BMFF / AVI / MKV", magic: "66 74 79 70 (\"ftyp\") @ offset 4", details: "Universal fallback container parser", codecs: "H.264 / H.265 / MJPEG" },
];

/** Universal Diagnostic Studio fallback result, shaped like POST /forensic/universal-diagnose */
// Counted from the demo records above, so the dashboard matches what the other screens show.
export const mockMetrics = {
  cases: mockCases.length,
  evidenceFiles: mockEvidence.length,
  cameras: mockCameras.length,
  ledgerEntries: mockLedgerEvents.length,
};

export function mockDiagnosis(file) {
  const isImage = file.type.startsWith("image/");
  const looksEdited = /edit|photoshop|export|copy/i.test(file.name);
  return {
    filename: file.name,
    size_bytes: file.size,
    media_kind: isImage ? "image" : file.type.startsWith("video/") ? "video" : "raw",
    recovery: {
      health: "HEALTHY",
      fragments_found: isImage ? 1 : 5,
      playable_units: isImage ? 1 : 4,
      notes: "Container headers intact; no unallocated carving required.",
    },
    detections: isImage
      ? [{ label: "Person", confidence: 0.91 }, { label: "Object", confidence: 0.77 }]
      : [{ label: "Person", confidence: 0.93 }, { label: "Vehicle", confidence: 0.88 }, { label: "Motion", confidence: 0.76 }],
    timeline: {
      fps: isImage ? null : 25,
      duration_sec: isImage ? 0 : 14.2,
      keyframe_interval: isImage ? null : 25,
      cadence_breaks: looksEdited ? ["T: 00:04.2s – 00:06.5s"] : [],
    },
    tamper: {
      verdict: looksEdited ? "MODIFICATION_DETECTED" : "AUTHENTIC_ORIGINAL",
      changes: looksEdited
        ? ["Adobe Photoshop metadata tag present", isImage ? "ELA shows discontinuous compression near the right edge" : "FFmpeg 'Lavf' transcoder marker in container"]
        : [],
      software_tags: looksEdited ? ["Adobe Photoshop"] : [],
    },
  };
}
