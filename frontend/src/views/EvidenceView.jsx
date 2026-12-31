import { useEffect, useState } from "react";
import { FolderLock, Lock, Upload, Radio } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { sha256File } from "../utils/crypto.js";
import { formatBytes, formatDateTime } from "../utils/format.js";

/**
 * Write-blocked evidence ingestion.
 * Flow: pick file -> SHA-256 computed in-browser (Web Crypto) -> upload to
 * backend, which locks the original (chmod 0o444), makes a forensic copy and
 * records the dual hash baseline (SHA-256 + MD5).
 */
export default function EvidenceView({ caseId }) {
  const [evidence, setEvidence] = useState([]);
  const [pending, setPending] = useState(null);     // { file, sha256 }
  const [evidenceType, setEvidenceType] = useState("video");
  const [busy, setBusy] = useState(false);
  const [rtspUrl, setRtspUrl] = useState("rtsp://192.168.1.64:554/Streaming/Channels/101");
  const [rtspStatus, setRtspStatus] = useState(null);
  const [error, setError] = useState("");
  const [rtspError, setRtspError] = useState("");

  useEffect(() => { api.getEvidence(caseId).then(setEvidence).catch((err) => setError(err.message)); }, [caseId]);

  async function choose(file) {
    setBusy(true);
    setError("");
    const sha256 = await sha256File(file);
    setPending({ file, sha256 });
    setBusy(false);
  }

  async function ingest() {
    if (!pending) return;
    setBusy(true);
    setError("");
    try {
      const record = await api.uploadEvidence(caseId, pending.file, { evidence_type: evidenceType, client_sha256: pending.sha256 });
      setEvidence((list) => [record, ...list]);
      setPending(null);
    } catch (err) {
      setError(`Not ingested: ${err.message}`);
    }
    setBusy(false);
  }

  async function startRtsp() {
    setRtspStatus(null);
    setRtspError("");
    try {
      setRtspStatus(await api.ingestRtsp(caseId, rtspUrl));
    } catch (err) {
      setRtspError(err.message);
    }
  }

  return (
    <>
      <div className="grid grid-2">
        <Panel title="Ingest evidence file" icon={Upload}>
          <FileDropZone onFile={choose} label="Drop video, image, disk dump or document" hint="SHA-256 is computed locally before upload so you can compare it with the backend baseline." />
          {busy && !pending && <div className="muted small" style={{ marginTop: 10 }}>Hashing…</div>}
          <ErrorAlert message={error} />
          {pending && (
            <div className="stack" style={{ marginTop: 14 }}>
              <div className="row">
                <strong>{pending.file.name}</strong>
                <span className="muted">{formatBytes(pending.file.size)}</span>
              </div>
              <HashDisplay label="Client SHA-256 (Web Crypto)" value={pending.sha256} />
              <label className="field">
                Evidence type
                <select className="input" value={evidenceType} onChange={(e) => setEvidenceType(e.target.value)}>
                  <option value="video">Video clip</option>
                  <option value="image">Still image / snapshot</option>
                  <option value="disk_image">Raw disk image</option>
                  <option value="pdf">PDF document</option>
                  <option value="word">Word document</option>
                  <option value="spreadsheet">Spreadsheet (Excel, CSV)</option>
                  <option value="presentation">Presentation (PowerPoint)</option>
                  <option value="text_log">Text / log file</option>
                  <option value="other">Other file</option>
                </select>
              </label>
              <button className="btn btn-primary" disabled={busy} onClick={ingest}><Lock size={16} /> Ingest with write-block & dual hash</button>
            </div>
          )}
        </Panel>

        <Panel title="Live RTSP surveillance intake" icon={Radio}>
          <div className="stack">
            <label className="field">
              RTSP stream URL
              <input className="input mono" value={rtspUrl} onChange={(e) => setRtspUrl(e.target.value)} />
            </label>
            <button className="btn" onClick={startRtsp}>Start intake</button>
            <ErrorAlert message={rtspError} />
            {rtspStatus &&<div className="alert alert-info"><span>Intake {rtspStatus.status} for <span className="mono">{rtspStatus.url}</span></span></div>}
          </div>
        </Panel>
      </div>

      <Panel title="Case evidence (read-only originals)" icon={FolderLock}>
        <table className="table">
          <thead><tr><th>ID</th><th>File</th><th>Type</th><th>Size</th><th>SHA-256</th><th>MD5</th><th>Lock</th><th>Ingested</th></tr></thead>
          <tbody>
            {evidence.map((e) => (
              <tr key={e.evidence_id}>
                <td className="mono">{e.evidence_id}</td>
                <td>{e.filename}</td>
                <td><Badge tone="cyan">{e.evidence_type}</Badge></td>
                <td>{formatBytes(e.size_bytes)}</td>
                <td className="mono">{String(e.hash_sha256).slice(0, 16)}…</td>
                <td className="mono">{String(e.hash_md5).slice(0, 16)}…</td>
                <td>{e.is_read_only ? <Badge tone="emerald"><Lock size={11} /> 0o444</Badge> : <Badge tone="crimson">writable</Badge>}</td>
                <td className="muted">{formatDateTime(e.ingested_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  );
}
