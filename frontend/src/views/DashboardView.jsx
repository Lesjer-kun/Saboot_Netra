import { useEffect, useState } from "react";
import { Activity, Briefcase, GitBranch } from "lucide-react";
import Panel from "../components/Panel.jsx";
import StatCard from "../components/StatCard.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { formatDateTime } from "../utils/format.js";

const PIPELINE = [
  "Hardware & filesystem identification (HIK-FS, DHFS, CPFS, SafeFS)",
  "Write-blocked ingestion & dual hashes (SHA-256 + MD5 baseline)",
  "Deleted video recovery & raw sector carving (NALU 00 00 00 01)",
  "Multi-camera clock normalization & unified incident timeline",
  "AI spatial correlation & optical feature detection",
  "Immutable blockchain custody ledger & audit trail",
  "Section 65B judicial PDF certification",
];

/** Investigation command dashboard: accuracy HUD, pipeline and case list. */
export default function DashboardView({ onNavigate }) {
  const [metrics, setMetrics] = useState(null);
  const [cases, setCases] = useState([]);

  const [error, setError] = useState("");

  useEffect(() => {
    api.getMetrics().then(setMetrics).catch((err) => setError(err.message));
    api.getCases().then(setCases).catch((err) => setError(err.message));
  }, []);

  return (
    <>
      <ErrorAlert message={error} />
      <div className="grid grid-4">
        <StatCard label="Sector recovery rate" value={metrics ? `${metrics.recoveryRate}%` : "…"} hint="NIST CFReDS vectors" color="emerald" />
        <StatCard label="Timestamp precision" value={metrics ? `±${metrics.timestampPrecision}s` : "…"} hint="vs. master NTP anchor" color="cyan" />
        <StatCard label="CV precision (mAP@50)" value={metrics ? `${metrics.cvPrecision}%` : "…"} hint={metrics ? `Recall ${metrics.cvRecall}% · F1 ${metrics.f1}%` : ""} color="purple" />
        <StatCard label="Hash baseline match" value={metrics ? `${metrics.hashMatch}%` : "…"} hint="ISO/IEC 27037" color="amber" />
      </div>

      <div className="grid grid-2">
        <Panel title="Forensic pipeline" icon={GitBranch}>
          <div className="pipeline">
            {PIPELINE.map((step, i) => (
              <div className="pipeline-step" key={step}>
                <div className="pipeline-num">{i + 1}</div>
                <div>{step}</div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Quick actions" icon={Activity}>
          <div className="stack">
            <button className="btn btn-primary" onClick={() => onNavigate("studio")}>Open Universal Diagnostic Studio</button>
            <button className="btn" onClick={() => onNavigate("evidence")}>Ingest new evidence (write-blocked)</button>
            <button className="btn" onClick={() => onNavigate("recovery")}>Carve deleted footage from a disk dump</button>
            <button className="btn" onClick={() => onNavigate("ledger")}>Verify chain-of-custody ledger</button>
            <button className="btn" onClick={() => onNavigate("reports")}>Generate Section 65B certificate</button>
          </div>
        </Panel>
      </div>

      <Panel title="Active investigations" icon={Briefcase}>
        <table className="table">
          <thead>
            <tr><th>Case #</th><th>Name</th><th>Investigator</th><th>Organization</th><th>Priority</th><th>Status</th><th>Opened</th></tr>
          </thead>
          <tbody>
            {cases.map((c) => (
              <tr key={c.case_id}>
                <td className="mono">{c.case_number}</td>
                <td>{c.name}</td>
                <td>{c.investigator_name}</td>
                <td>{c.organization}</td>
                <td><Badge tone={toneFor(c.priority)}>{c.priority}</Badge></td>
                <td><Badge tone={toneFor(c.status)}>{c.status}</Badge></td>
                <td className="muted">{formatDateTime(c.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  );
}
