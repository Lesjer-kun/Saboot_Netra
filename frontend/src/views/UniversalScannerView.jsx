import { useRef, useState } from "react";
import { ScanSearch, Recycle, Eye, Clock, ShieldCheck, ShieldAlert } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { sha256File } from "../utils/crypto.js";
import { formatBytes } from "../utils/format.js";

/**
 * Error Level Analysis in the browser:
 * draw image -> re-encode as JPEG at 90% via canvas.toBlob -> pixel diff ×10.
 * Regions that were pasted/edited compress differently and glow brighter.
 */
async function runEla(file, outCanvas, quality = 0.9) {
  const bitmap = await createImageBitmap(file);
  const w = Math.min(bitmap.width, 720), h = Math.round(bitmap.height * (w / bitmap.width));
  const base = document.createElement("canvas"); base.width = w; base.height = h;
  const bctx = base.getContext("2d"); bctx.drawImage(bitmap, 0, 0, w, h);

  const jpeg = await new Promise((r) => base.toBlob(r, "image/jpeg", quality));
  const re = await createImageBitmap(jpeg);
  const rc = document.createElement("canvas"); rc.width = w; rc.height = h;
  const rctx = rc.getContext("2d"); rctx.drawImage(re, 0, 0, w, h);

  const a = bctx.getImageData(0, 0, w, h).data, b = rctx.getImageData(0, 0, w, h).data;
  const out = bctx.createImageData(w, h);
  let total = 0;
  for (let i = 0; i < a.length; i += 4) {
    const d = (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2])) / 3;
    const v = Math.min(255, d * 10);
    out.data[i] = v; out.data[i + 1] = v * 0.4; out.data[i + 2] = 255 - v; out.data[i + 3] = 255;
    total += d;
  }
  outCanvas.width = w; outCanvas.height = h;
  outCanvas.getContext("2d").putImageData(out, 0, 0);
  return { meanError: total / (a.length / 4) };
}

/** Universal Forensic Diagnostic Studio: one drop, four pillars. */
export default function UniversalScannerView() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [hash, setHash] = useState("");
  const [report, setReport] = useState(null);
  const [ela, setEla] = useState(null);
  const [busy, setBusy] = useState(false);
  const elaRef = useRef(null);
  const [error, setError] = useState("");

  async function diagnose(f) {
    setBusy(true); setReport(null); setEla(null); setError("");
    setFile(f);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f.type.startsWith("image/") || f.type.startsWith("video/") ? URL.createObjectURL(f) : null);
    setHash(await sha256File(f));
    try {
      const [result] = await Promise.all([
        api.universalDiagnose(f),
        f.type.startsWith("image/") && elaRef.current ? runEla(f, elaRef.current).then(setEla).catch(() => null) : Promise.resolve(),
      ]);
      setReport(result);
    } catch (err) {
      setError(`No verdict: ${err.message}`);
    }
    setBusy(false);
  }

  const modified = report?.tamper?.verdict === "MODIFICATION_DETECTED";

  return (
    <>
      <Panel title="Universal Forensic Diagnostic Studio — 4-in-1 pipeline" icon={ScanSearch}>
        <FileDropZone onFile={diagnose} label="Drop any video, photo, or corrupted/raw disk file" hint="Runs Recovery · AI Detection · Timeline · Tamper Audit in one pass." />
        {file && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{file.name}</strong><span className="muted">{formatBytes(file.size)} · {file.type || "application/octet-stream"}</span>{busy && <Badge tone="amber">analysing…</Badge>}</div>
            <HashDisplay label="SHA-256 baseline" value={hash} />
          </div>
        )}
      </Panel>

      <ErrorAlert message={error} />

      {report && (
        <>
          <div className={`alert ${modified ? "alert-danger" : "alert-ok"}`}>
            {modified ? <ShieldAlert size={22} /> : <ShieldCheck size={22} />}
            <div>
              <div className="verdict">{modified ? "HAS IT CHANGED? YES" : "HAS IT CHANGED? NO"}</div>
              <div className="small">Verdict: <strong>{report.tamper.verdict}</strong>{report.tamper.changes.length > 0 && <> — {report.tamper.changes.join("; ")}</>}</div>
            </div>
          </div>

          <div className="grid grid-4">
            <Panel title="1 · Recovery" icon={Recycle}>
              <div className="stack small">
                <div>Health: <Badge tone={report.recovery.health === "HEALTHY" ? "emerald" : "crimson"}>{report.recovery.health}</Badge></div>
                <div>Fragments found: <strong>{report.recovery.fragments_found}</strong></div>
                <div>Playable units: <strong>{report.recovery.playable_units}</strong></div>
                <div className="muted">{report.recovery.notes}</div>
              </div>
            </Panel>
            <Panel title="2 · AI detection" icon={Eye}>
              <div className="stack small">
                {report.detections.map((d, i) => <div key={i}><Badge tone={toneFor(d.label)}>{d.label}</Badge> {(d.confidence * 100).toFixed(0)}%</div>)}
                {report.detections.length === 0 && <div className="muted">No objects localized.</div>}
              </div>
            </Panel>
            <Panel title="3 · Timeline" icon={Clock}>
              <div className="stack small">
                <div>FPS: <strong>{report.timeline.fps ?? "n/a"}</strong></div>
                <div>Duration: <strong>{report.timeline.duration_sec}s</strong></div>
                <div>Keyframe interval: <strong>{report.timeline.keyframe_interval ?? "n/a"}</strong></div>
                <div>Cadence breaks: {report.timeline.cadence_breaks.length ? report.timeline.cadence_breaks.map((c) => <Badge key={c} tone="crimson">{c}</Badge>) : <Badge tone="emerald">none</Badge>}</div>
              </div>
            </Panel>
            <Panel title="4 · Tamper audit" icon={ShieldCheck}>
              <div className="stack small">
                <div>Software tags: {report.tamper.software_tags.length ? report.tamper.software_tags.join(", ") : <span className="muted">none</span>}</div>
                {report.tamper.changes.map((c) => <div key={c}>• {c}</div>)}
                {ela && <div>ELA mean error: <strong>{ela.meanError.toFixed(2)}</strong> {ela.meanError > 6 ? <Badge tone="amber">elevated</Badge> : <Badge tone="emerald">uniform</Badge>}</div>}
              </div>
            </Panel>
          </div>
        </>
      )}

      <div className="grid grid-2">
        <Panel title="Preview">
          {preview && file?.type.startsWith("image/") && <img src={preview} alt="evidence preview" style={{ width: "100%", borderRadius: 8 }} />}
          {preview && file?.type.startsWith("video/") && <video src={preview} controls style={{ width: "100%", borderRadius: 8 }} />}
          {file && !preview && <div className="muted small">Raw/binary file — no visual preview. Use the Deleted Recovery module to carve keyframes.</div>}
          {!file && <div className="muted small">Preview appears here after you drop a file.</div>}
        </Panel>
        <Panel title="Error Level Analysis heatmap (images)">
          <canvas ref={elaRef} className="canvas-frame" style={{ display: ela ? "block" : "none" }} />
          {!ela && <div className="muted small">Drop a JPEG/PNG photo. Bright regions compress differently from their surroundings, which typically indicates splicing or local edits.</div>}
        </Panel>
      </div>
    </>
  );
}
