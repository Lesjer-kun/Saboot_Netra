import { useEffect, useRef, useState } from "react";
import { Recycle, Download, ChevronLeft, ChevronRight, Search } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { scanBuffer, findJpegEnd } from "../utils/signatures.js";
import { formatBytes, downloadBlob } from "../utils/format.js";

/**
 * Deleted video recovery & raw sector carver.
 * 1. FileReader loads the dump into memory.
 * 2. scanBuffer() finds NALU / DHAV / JPEG signatures (client-side preview).
 * 3. JPEG hits are sliced out and painted on a Canvas with frame stepping.
 * 4. The same file is posted to the backend carver for confidence scoring.
 */
export default function RecoveryView() {
  const [file, setFile] = useState(null);
  const [bytes, setBytes] = useState(null);
  const [hash, setHash] = useState("");
  const [hits, setHits] = useState([]);
  const [frames, setFrames] = useState([]);       // [{ offset, blob }]
  const [frameIdx, setFrameIdx] = useState(0);
  const [backendFragments, setBackendFragments] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const canvasRef = useRef(null);

  async function load(f) {
    setBusy(true);
    setFile(f);
    // FileReader API as named in the stack; File.arrayBuffer() would also work.
    const buffer = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsArrayBuffer(f);
    });
    const data = new Uint8Array(buffer);
    setBytes(data);
    setHash(await sha256Hex(data));

    const found = scanBuffer(data);
    setHits(found);

    // Carve JPEG keyframes: from each SOI (FF D8 FF) to the next EOI (FF D9).
    const jpegs = [];
    for (const h of found) {
      if (h.signature.kind !== "image" || jpegs.length >= 24) continue;
      const end = findJpegEnd(data, h.offset);
      if (end > 0) jpegs.push({ offset: h.offset, blob: new Blob([data.slice(h.offset, end)], { type: "image/jpeg" }) });
    }
    setFrames(jpegs);
    setFrameIdx(0);

    setError("");
    setBackendFragments([]);
    try {
      const res = await api.carve(f);
      setBackendFragments(res.fragments ?? []);
    } catch (err) {
      setError(`Backend carver: ${err.message} The results below come from the in-browser scan only.`);
    }
    setBusy(false);
  }

  // Paint the current carved frame on the canvas whenever it changes.
  useEffect(() => {
    const frame = frames[frameIdx];
    const canvas = canvasRef.current;
    if (!frame || !canvas) return;
    const url = URL.createObjectURL(frame.blob);
    const img = new Image();
    img.onload = () => {
      canvas.width = img.width;
      canvas.height = img.height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0);
      ctx.fillStyle = "rgba(0,0,0,0.6)";
      ctx.fillRect(0, 0, 260, 24);
      ctx.fillStyle = "#ffffff";
      ctx.font = "13px monospace";
      ctx.fillText(`CARVED @ 0x${frame.offset.toString(16).toUpperCase().padStart(8, "0")}`, 8, 16);
      URL.revokeObjectURL(url);
    };
    img.src = url;
  }, [frames, frameIdx]);

  function exportFragment(offset, length, ext) {
    const slice = bytes.slice(offset, Math.min(bytes.length, offset + length));
    downloadBlob(new Blob([slice]), `carved_0x${offset.toString(16)}.${ext}`);
  }

  const summary = hits.reduce((acc, h) => { acc[h.signature.name] = (acc[h.signature.name] || 0) + 1; return acc; }, {});

  return (
    <>
      <Panel title="Raw sector carver" icon={Recycle}>
        <FileDropZone onFile={load} label="Drop a disk dump (.img/.raw/.bin), corrupted clip or .dav file" hint="Scans for H.264/H.265 NALU start codes (00 00 00 01), DHAV packets and JPEG keyframes." />
        {file && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{file.name}</strong><span className="muted">{formatBytes(file.size)}</span>{busy && <Badge tone="amber">scanning…</Badge>}</div>
            <HashDisplay label="SHA-256 of source (unchanged by carving)" value={hash} />
            <div className="row">
              {Object.entries(summary).map(([name, n]) => <Badge key={name} tone="cyan">{name}: {n}</Badge>)}
              {!busy && hits.length === 0 && <span className="muted small">No elementary stream signatures found in this file.</span>}
            </div>
          </div>
        )}
      </Panel>

      <ErrorAlert message={error} />

      {file && (
        <div className="grid grid-2">
          <Panel title="Reconstructed keyframes (Canvas)" icon={Search}
            actions={frames.length > 0 && (
              <>
                <button className="btn btn-sm" onClick={() => setFrameIdx((i) => Math.max(0, i - 1))}><ChevronLeft size={14} /></button>
                <span className="small muted">{frameIdx + 1} / {frames.length}</span>
                <button className="btn btn-sm" onClick={() => setFrameIdx((i) => Math.min(frames.length - 1, i + 1))}><ChevronRight size={14} /></button>
                <button className="btn btn-sm" onClick={() => downloadBlob(frames[frameIdx].blob, `keyframe_0x${frames[frameIdx].offset.toString(16)}.jpg`)}><Download size={14} /> .jpg</button>
              </>
            )}>
            {frames.length ? <canvas ref={canvasRef} className="canvas-frame" /> : <div className="muted small">No JPEG keyframes carved from this file. H.264/H.265 fragments need the backend decoder (OpenCV) for playback.</div>}
          </Panel>

          <Panel title="Signature hits (first 500)">
            <div style={{ maxHeight: 360, overflow: "auto" }}>
              <table className="table">
                <thead><tr><th>Offset</th><th>Signature</th><th>Kind</th><th></th></tr></thead>
                <tbody>
                  {hits.map((h, i) => (
                    <tr key={i}>
                      <td className="mono">0x{h.offset.toString(16).toUpperCase().padStart(8, "0")}</td>
                      <td><Badge tone={h.signature.color}>{h.signature.name}</Badge></td>
                      <td className="muted">{h.signature.kind}</td>
                      <td><button className="btn btn-sm" onClick={() => exportFragment(h.offset, 2 * 1024 * 1024, h.signature.kind === "image" ? "jpg" : "h264")}><Download size={12} /></button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {backendFragments.length > 0 && (
        <Panel title="Carver confidence report">
          <table className="table">
            <thead><tr><th>Cluster offset</th><th>Signature</th><th>Codec</th><th>Est. duration</th><th>Confidence</th><th>Status</th></tr></thead>
            <tbody>
              {backendFragments.map((f) => (
                <tr key={f.record_id}>
                  <td className="mono">0x{Number(f.cluster_offset).toString(16).toUpperCase().padStart(8, "0")}</td>
                  <td className="mono">{f.hex_signature}</td>
                  <td>{f.codec}</td>
                  <td>{f.estimated_duration_sec ? `${f.estimated_duration_sec}s` : "—"}</td>
                  <td>{Math.round(f.confidence * 100)}%</td>
                  <td><Badge tone={toneFor(f.recovery_status)}>{f.recovery_status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}
    </>
  );
}
