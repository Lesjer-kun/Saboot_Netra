import { useEffect, useState } from "react";
import { Blocks, CheckCircle2, AlertTriangle, Bug, Link2 } from "lucide-react";
import Panel from "../components/Panel.jsx";
import Badge from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { mockLedgerEvents } from "../services/mockData.js";
import { sealChain, verifyChain, GENESIS_HASH } from "../utils/custody.js";
import { formatDateTime } from "../utils/format.js";

/**
 * Blockchain-style chain-of-custody explorer.
 * Blocks come from the backend when available, otherwise the mock events are
 * sealed locally. Verification always runs locally too, so the UI can prove
 * the chain by itself: break a block and watch every later block invalidate.
 */
export default function LedgerView({ caseId }) {
  const [blocks, setBlocks] = useState([]);
  const [verdict, setVerdict] = useState(null);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);

  /** Demo blocks are used only when the backend is down (getLedger returns null). */
  async function load() {
    try {
      const fromBackend = await api.getLedger(caseId);
      setBlocks(fromBackend ?? await sealChain(mockLedgerEvents));
      setVerdict(null);
      setError("");
      setLoaded(true);
    } catch (err) {
      setBlocks([]);
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, [caseId]);

  async function verify() {
    setVerdict(await verifyChain(blocks));
  }

  /** Simulate a rogue edit: change the actor name of block #2 without re-hashing. */
  async function tamperBlock() {
    const copy = blocks.map((b) => ({ ...b }));
    if (copy[2]) copy[2].actor_name = "UNKNOWN ACTOR";
    setBlocks(copy);
    setVerdict(await verifyChain(copy));
  }

  return (
    <>
      <Panel
        title="Chain-of-custody ledger"
        icon={Blocks}
        actions={
          <>
            <button className="btn btn-primary btn-sm" disabled={!blocks.length} onClick={verify}><Link2 size={14} /> Verify chain</button>
            <button className="btn btn-danger btn-sm" disabled={blocks.length < 3} onClick={tamperBlock}><Bug size={14} /> Tamper block #2</button>
            <button className="btn btn-sm" onClick={load}>Reset</button>
          </>
        }
      >
        <div className="small muted" style={{ marginBottom: 12 }}>
          CurrentHash = SHA256(PreviousHash + Timestamp + Actor + Action + Payload). Genesis previous hash is 64 zeroes.
        </div>
        <ErrorAlert message={error} />
        {loaded && !error && !blocks.length && <div className="muted small">No blocks recorded for this case yet.</div>}
        {verdict && (
          verdict.valid ? (
            <div className="alert alert-ok"><CheckCircle2 size={18} /><span><strong>CHAIN VALID</strong> — all {blocks.length} blocks re-hashed from Genesis to tip without discrepancy.</span></div>
          ) : (
            <div className="alert alert-danger"><AlertTriangle size={18} /><span><strong>CHAIN BROKEN at block #{verdict.brokenIndex}</strong> — {verdict.reason}. Every block after it is now untrusted.</span></div>
          )
        )}
      </Panel>

      <div className="stack">
        {blocks.map((b, i) => {
          const status = verdict ? (verdict.valid || b.block_number < verdict.brokenIndex ? "ok" : "broken") : "";
          return (
            <div key={b.block_number}>
              {i > 0 && <div className="block-link">↓</div>}
              <div className={`block-card ${status}`}>
                <div className="row" style={{ marginBottom: 8 }}>
                  <Badge tone="cyan">Block #{b.block_number}</Badge>
                  <Badge tone="purple">{b.action}</Badge>
                  <span className="muted small">{formatDateTime(b.timestamp)}</span>
                  <span className="spacer" />
                  <span className="small">Actor: <strong>{b.actor_name}</strong></span>
                </div>
                <div className="small" style={{ marginBottom: 8 }}>{b.payload}</div>
                <div className="grid grid-2">
                  <div className="hash-box"><div className="hash-label">Previous hash</div><div className="mono muted">{b.previous_hash === GENESIS_HASH ? "GENESIS (64 × 0)" : b.previous_hash}</div></div>
                  <div className="hash-box"><div className="hash-label">Current hash</div><div className="mono">{b.current_hash}</div></div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}
