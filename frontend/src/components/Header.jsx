import { Wifi, WifiOff, Briefcase } from "lucide-react";
import Badge from "./Badge.jsx";

/** Top bar: current view title, active case selector and backend status pill. */
export default function Header({ title, cases, activeCaseId, onCaseChange, backendOnline }) {
  return (
    <header className="header">
      <h1>{title}</h1>
      <div className="header-right">
        <div className="row">
          <Briefcase size={16} className="muted" />
          <select className="input" style={{ width: 280 }} value={activeCaseId ?? ""} onChange={(e) => onCaseChange(Number(e.target.value))}>
            {cases.map((c) => (
              <option key={c.case_id} value={c.case_id}>{c.case_number} — {c.name}</option>
            ))}
          </select>
        </div>
        {backendOnline === null ? (
          <Badge tone="muted">Checking backend…</Badge>
        ) : backendOnline ? (
          <Badge tone="emerald"><Wifi size={12} /> FastAPI online</Badge>
        ) : (
          <Badge tone="amber"><WifiOff size={12} /> Demo mode (mock data)</Badge>
        )}
      </div>
    </header>
  );
}
