/**
 * Byte signatures used by the sector carver (backend/app/recovery/carver.py)
 * and the vendor adapters. Scanning them in the browser gives an instant
 * preview before the backend does the heavy, full-disk carve.
 */

export const STREAM_SIGNATURES = [
  { name: "H.264 SPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x67], kind: "video", color: "cyan" },
  { name: "H.264 PPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x68], kind: "video", color: "cyan" },
  { name: "H.264 IDR frame", bytes: [0x00, 0x00, 0x00, 0x01, 0x65], kind: "video", color: "cyan" },
  { name: "H.265 VPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x40], kind: "video", color: "purple" },
  { name: "Dahua DHAV",      bytes: [0x44, 0x48, 0x41, 0x56],       kind: "container", color: "amber" },
  { name: "MP4 ftyp atom",   bytes: [0x66, 0x74, 0x79, 0x70],       kind: "container", color: "amber" },
  { name: "JPEG SOI",        bytes: [0xff, 0xd8, 0xff],             kind: "image", color: "emerald" },
];

export const VENDOR_MAGIC = [
  { vendor: "Hikvision", filesystem: "HIK-FS", bytes: [0x48, 0x49, 0x4b] },                // "HIK"
  { vendor: "Dahua",     filesystem: "DHFS",   bytes: [0x44, 0x41, 0x48, 0x55, 0x41] },    // "DAHUA"
  { vendor: "Dahua",     filesystem: "DHFS",   bytes: [0x44, 0x48, 0x41, 0x56] },          // "DHAV"
  { vendor: "CP Plus",   filesystem: "CPFS",   bytes: [0x43, 0x50, 0x50, 0x4c, 0x55, 0x53] }, // "CPPLUS"
  { vendor: "Matrix",    filesystem: "SafeFS", bytes: [0x4d, 0x41, 0x54, 0x52, 0x49, 0x58] }, // "MATRIX"
  { vendor: "Generic ISO-BMFF", filesystem: "MP4/MOV", bytes: [0x66, 0x74, 0x79, 0x70] },  // "ftyp" (offset 4)
];

/** Does `bytes` occur at position `pos` inside `data`? */
function matchesAt(data, pos, bytes) {
  if (pos + bytes.length > data.length) return false;
  for (let i = 0; i < bytes.length; i++) if (data[pos + i] !== bytes[i]) return false;
  return true;
}

/**
 * Linear scan of a Uint8Array for all signatures.
 * Returns [{ offset, signature }] sorted by offset, capped at maxHits.
 */
export function scanBuffer(data, maxHits = 500) {
  const hits = [];
  for (let pos = 0; pos < data.length && hits.length < maxHits; pos++) {
    for (const sig of STREAM_SIGNATURES) {
      if (matchesAt(data, pos, sig.bytes)) {
        hits.push({ offset: pos, signature: sig });
        break;
      }
    }
  }
  return hits;
}

/** Look at the first bytes of a file and guess the DVR vendor. */
export function identifyVendor(headerBytes) {
  const limit = Math.min(headerBytes.length, 64);
  for (let pos = 0; pos < limit; pos++) {
    for (const magic of VENDOR_MAGIC) {
      if (matchesAt(headerBytes, pos, magic.bytes)) return { ...magic, offset: pos };
    }
  }
  return null;
}

/** Find the JPEG End-Of-Image marker (FF D9) after `start`. */
export function findJpegEnd(data, start, maxLen = 5 * 1024 * 1024) {
  const end = Math.min(data.length - 1, start + maxLen);
  for (let pos = start + 2; pos < end; pos++) {
    if (data[pos] === 0xff && data[pos + 1] === 0xd9) return pos + 2;
  }
  return -1;
}

/** Classic hex-dump text, marking byte ranges listed in `highlights` ([start,end) pairs). */
export function hexDump(bytes, bytesPerRow = 16) {
  const lines = [];
  for (let row = 0; row < bytes.length; row += bytesPerRow) {
    const slice = Array.from(bytes.slice(row, row + bytesPerRow));
    const hex = slice.map((b) => b.toString(16).padStart(2, "0")).join(" ");
    const ascii = slice.map((b) => (b >= 32 && b < 127 ? String.fromCharCode(b) : ".")).join("");
    lines.push(`${row.toString(16).padStart(8, "0")}  ${hex.padEnd(bytesPerRow * 3 - 1)}  ${ascii}`);
  }
  return lines.join("\n");
}
