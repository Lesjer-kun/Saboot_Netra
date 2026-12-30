/**
 * Single place that talks to the FastAPI backend with the native fetch API.
 * Calls are wrapped in withFallback() so the UI still works (with demo data)
 * when the backend is down. When the backend is up, errors are passed to the
 * view, so a rejected request is never shown as a success.
 *
 * Endpoint names follow the modules in TECHNOLOGY_STACK.md. Adjust the paths
 * here if your backend routes differ; the views never build URLs themselves.
 */
import * as mock from "./mockData.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

async function request(path, { method = "GET", body, headers = {}, timeoutMs = 20000, raw = false } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const isJson = body && !(body instanceof FormData);
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      body: isJson ? JSON.stringify(body) : body,
      headers: isJson ? { "Content-Type": "application/json", ...headers } : headers,
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(await errorMessage(res, path));
    return raw ? res : await res.json();
  } finally {
    clearTimeout(timer);
  }
}

async function errorMessage(res, path) {
  const detail = (await res.json().catch(() => null))?.detail;
  // FastAPI answers "Not Found" for a route that does not exist.
  if (res.status === 404 && detail === "Not Found") return "This feature is not available in the backend yet.";
  return typeof detail === "string" ? detail : `HTTP ${res.status} on ${path}`;
}

async function withFallback(call, fallback) {
  try {
    return await call();
  } catch (err) {
    if (await api.health()) throw err;
    console.warn("[api] backend unavailable, using demo data:", err.message);
    return typeof fallback === "function" ? fallback() : fallback;
  }
}

function formData(file, extra = {}) {
  const fd = new FormData();
  fd.append("file", file, file.name);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, String(v)));
  return fd;
}

export const api = {
  /** true when FastAPI answers /health, false otherwise */
  async health() {
    try { await request("/health", { timeoutMs: 4000 }); return true; } catch { return false; }
  },

  getMetrics: () => withFallback(() => request("/metrics"), mock.mockMetrics),
  getCases: () => withFallback(() => request("/cases"), mock.mockCases),
  getAdapters: () => withFallback(() => request("/adapters"), mock.mockAdapters),

  getEvidence: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/evidence`), () => mock.mockEvidence.filter((e) => e.case_id === caseId)),

  uploadEvidence: (caseId, file, meta) =>
    withFallback(
      () => request(`/cases/${caseId}/evidence`, { method: "POST", body: formData(file, meta) }),
      () => ({ evidence_id: Date.now(), case_id: caseId, filename: file.name, evidence_type: meta.evidence_type, size_bytes: file.size, hash_sha256: meta.client_sha256, hash_md5: "(computed by backend)", is_read_only: true, ingested_at: new Date().toISOString() })
    ),

  ingestRtsp: (caseId, url) =>
    withFallback(() => request(`/cases/${caseId}/rtsp`, { method: "POST", body: { url } }), { status: "queued", url }),

  verifyIntegrity: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/verify`, { method: "POST" }), {
      is_valid: true, tamper_detected: false, checked_at: new Date().toISOString(),
    }),

  simulateTamper: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/simulate-tamper`, { method: "POST" }), {
      is_valid: false, tamper_detected: true, first_mutated_offset: "0x0001B420", checked_at: new Date().toISOString(),
    }),

  getTimeline: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/timeline`), { cameras: mock.mockCameras, events: mock.mockTimelineEvents }),

  updateCameraOffset: (cameraId, offsetSeconds) =>
    withFallback(
      () => request(`/cameras/${cameraId}/offset`, { method: "PATCH", body: { clock_offset_seconds: offsetSeconds } }),
      { camera_id: cameraId, clock_offset_seconds: offsetSeconds }
    ),

  getDetections: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/detections`), mock.mockDetections),

  carve: (file) =>
    withFallback(() => request("/recovery/carve", { method: "POST", body: formData(file), timeoutMs: 120000 }), { fragments: mock.mockRecoveryFragments }),

  getLedger: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/ledger`), null), // null => LedgerView seals mock events itself

  verifyLedger: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/ledger/verify`, { method: "POST" }), null),

  /** Returns a PDF Blob. There is no demo PDF, so errors always reach the view. */
  async generateReport(caseId) {
    const res = await request(`/cases/${caseId}/report`, { method: "POST", raw: true, timeoutMs: 60000 });
    return res.blob();
  },

  universalDiagnose: (file) =>
    withFallback(() => request("/forensic/universal-diagnose", { method: "POST", body: formData(file), timeoutMs: 180000 }), () => mock.mockDiagnosis(file)),
};
