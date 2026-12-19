/**
 * Client-side hashing with the native Web Crypto API (crypto.subtle).
 * No library needed: the browser ships SHA-256 in hardware-accelerated C++.
 * NOTE: Web Crypto does not implement MD5, so the MD5 half of the dual hash
 * is always produced by the FastAPI backend (hashlib).
 */

/** Turn an ArrayBuffer into a lowercase hex string ("ab12...") */
export function toHex(buffer) {
  return Array.from(new Uint8Array(buffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

/** SHA-256 of raw bytes (ArrayBuffer / Uint8Array) or a plain string. */
export async function sha256Hex(data) {
  const bytes = typeof data === "string" ? new TextEncoder().encode(data) : data;
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return toHex(digest);
}

/** SHA-256 of a File/Blob selected by the user. The whole file is read into memory. */
export async function sha256File(file) {
  const buffer = await file.arrayBuffer();
  return sha256Hex(buffer);
}
