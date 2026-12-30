import { useEffect, useState } from "react";
import { ShieldCheck, ShieldAlert, Bug, RefreshCw } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { formatDateTime } from "../utils/format.js";

/**
 * Dual-hash integrity + live tamper simulator.
 * Left panel is 100% in-browser: baseline hash -> flip one byte in a copy ->
 * re-hash -> "TAMPER DETECTED". Right panel calls the backend for stored evidence.
 */
export default function IntegrityView({ caseId }) {
  // --- Local simulator state ---
  const [original, setOriginal] = useState(null);   // Uint8Array of the chosen file
  const [working, setWorking] = useState(null);     // forensic working copy
  const [baseline, setBaseline] = useState("");
  const [current, setCurrent] = useState("");
  const [tamperInfo, setTamperInfo] = useState(null);
  const [fileName, setFileName] = useState("");

  // --- Backend verification state ---
  const [evidence, setEvidence] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getEvidence(caseId)
      .then((list) => { setEvidence(list); setSelectedId(list[0]?.evidence_id ?? null); })
      .catch((err) => setError(err.message));
  }, [caseId]);

  /** Run verify or tamper on the server, showing either its result or its error. */
  async function runOnServer(action) {
    setResult(null);
    setError("");
    try {
      setResult(await action(selectedId));
    } catch (err) {
      setError(err.message);
    }
  }

  async function load(file) {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const hash = await sha256Hex(bytes);
    setFileName(file.name);
    setOriginal(bytes);
    setWorking(bytes.slice());  // isolated working copy, like storage/evidence/forensic_copies/
    setBaseline(hash);
    setCurrent(hash);
    setTamperInfo(null);
  }

  async function verify() {
    setCurrent(await sha256Hex(working));
  }

  async function simulateTamper() {
    const copy = working.slice();
    const offset = Math.floor(Math.random() * copy.length);
    const before = copy[offset];
    copy[offset] = before ^ 0x01;              // flip a single bit
    setWorking(copy);
    setTamperInfo({ offset, before, after: copy[offset] });
    setCurrent(await sha256Hex(copy));
  }

  function restore() {
    setWorking(original.slice());
    setCurrent(baseline);
    setTamperInfo(null);
  }

  const tampered = baseline && current && baseline !== current;

  return (
    <div className="grid grid-2">
      <Panel title="Live tamper simulator (in-browser)" icon={Bug}>
        <FileDropZone onFile={load} label="Drop any file to establish a SHA-256 baseline" />
        {original && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{fileName}</strong><span className="muted">{original.length.toLocaleString()} bytes</span></div>
            <HashDisplay label="Baseline SHA-256 (sealed at ingestion)" value={baseline} />
            <HashDisplay label="Live SHA-256 of working copy" value={current} compare={baseline} />
            <div className="row">
              <button className="btn" onClick={verify}><RefreshCw size={16} /> Re-verify</button>
              <button className="btn btn-danger" onClick={simulateTamper}><Bug size={16} /> Flip one bit</button>
              <button className="btn" onClick={restore} disabled={!tamperInfo}>Restore copy</button>
            </div>
            {tampered ? (
              <div className="alert alert-danger">
                <ShieldAlert size={18} />
                <span>
                  <strong>TAMPER DETECTED</strong> — byte at offset 0x{tamperInfo?.offset.toString(16).toUpperCase().padStart(8, "0")} changed
                  from 0x{tamperInfo?.before.toString(16).padStart(2, "0")} to 0x{tamperInfo?.after.toString(16).padStart(2, "0")}. One bit is enough to break the digest.
                </span>
              </div>
            ) : (
              <div className="alert alert-ok"><ShieldCheck size={18} /><span>Integrity verified — working copy matches the sealed baseline bit-for-bit.</span></div>
            )}
          </div>
        )}
      </Panel>

      <Panel title="Backend verification of stored evidence" icon={ShieldCheck}>
        <div className="stack">
          <label className="field">
            Evidence item
            <select className="input" value={selectedId ?? ""} onChange={(e) => setSelectedId(Number(e.target.value))}>
              {evidence.map((e) => <option key={e.evidence_id} value={e.evidence_id}>#{e.evidence_id} · {e.filename}</option>)}
            </select>
          </label>
          {selectedId && (() => {
            const e = evidence.find((x) => x.evidence_id === selectedId);
            return e ? (
              <>
                <HashDisplay label="Baseline SHA-256" value={e.hash_sha256} />
                <HashDisplay label="Baseline MD5" value={e.hash_md5} />
              </>
            ) : null;
          })()}
          <div className="row">
            <button className="btn btn-primary" disabled={selectedId == null} onClick={() => runOnServer(api.verifyIntegrity)}>Recalculate from disk</button>
            <button className="btn btn-danger" disabled={selectedId == null} onClick={() => runOnServer(api.simulateTamper)}>Simulate tamper on server copy</button>
          </div>
          <ErrorAlert message={error} />
          {result && (
            <div className={`alert ${result.tamper_detected ? "alert-danger" : "alert-ok"}`}>
              {result.tamper_detected ? <ShieldAlert size={18} /> : <ShieldCheck size={18} />}
              <span>
                {result.tamper_detected ? <strong>TAMPER DETECTED</strong> : <strong>VERIFIED</strong>}
                {result.first_mutated_offset && <> · first mutated byte at <span className="mono">{result.first_mutated_offset}</span></>}
                <br /><span className="small">Checked {formatDateTime(result.checked_at)} · <Badge tone="muted">SHA-256 ∧ MD5</Badge></span>
              </span>
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}
