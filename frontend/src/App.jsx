import { useEffect, useState } from "react";
import {
  LayoutDashboard, ScanSearch, HardDrive, FolderLock, Recycle,
  ShieldCheck, Clock, Video, Blocks, FileText,
} from "lucide-react";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";
import ErrorAlert from "./components/ErrorAlert.jsx";
import { api } from "./services/api.js";

import DashboardView from "./views/DashboardView.jsx";
import UniversalScannerView from "./views/UniversalScannerView.jsx";
import AdaptersView from "./views/AdaptersView.jsx";
import EvidenceView from "./views/EvidenceView.jsx";
import RecoveryView from "./views/RecoveryView.jsx";
import IntegrityView from "./views/IntegrityView.jsx";
import TimelineView from "./views/TimelineView.jsx";
import VideoPlayerView from "./views/VideoPlayerView.jsx";
import LedgerView from "./views/LedgerView.jsx";
import ReportsView from "./views/ReportsView.jsx";

/**
 * Navigation is plain React state (no router library is listed in the stack).
 * Each entry pairs an id, a label, a Lucide icon and the view component.
 */
export const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, view: DashboardView },
  { id: "studio", label: "Diagnostic Studio", icon: ScanSearch, view: UniversalScannerView },
  { id: "adapters", label: "Device Adapters", icon: HardDrive, view: AdaptersView },
  { id: "evidence", label: "Evidence Ingestion", icon: FolderLock, view: EvidenceView },
  { id: "recovery", label: "Deleted Recovery", icon: Recycle, view: RecoveryView },
  { id: "integrity", label: "Hash Integrity", icon: ShieldCheck, view: IntegrityView },
  { id: "timeline", label: "Master Timeline", icon: Clock, view: TimelineView },
  { id: "player", label: "Video HUD", icon: Video, view: VideoPlayerView },
  { id: "ledger", label: "Custody Ledger", icon: Blocks, view: LedgerView },
  { id: "reports", label: "Section 65B Reports", icon: FileText, view: ReportsView },
];

export default function App() {
  const [activeView, setActiveView] = useState("dashboard");
  const [backendOnline, setBackendOnline] = useState(null);
  const [cases, setCases] = useState([]);
  const [activeCaseId, setActiveCaseId] = useState(null);
  const [error, setError] = useState("");

  // Runs once on mount: check backend health and load the case list.
  useEffect(() => {
    api.health().then(setBackendOnline);
    api.getCases().then((list) => {
      setCases(list);
      if (list.length) setActiveCaseId(list[0].case_id);
    }).catch((err) => setError(err.message));
  }, []);

  const current = NAV_ITEMS.find((n) => n.id === activeView) ?? NAV_ITEMS[0];
  const View = current.view;
  const activeCase = cases.find((c) => c.case_id === activeCaseId) ?? null;

  return (
    <div className="app-shell">
      <Sidebar items={NAV_ITEMS} activeId={activeView} onSelect={setActiveView} />
      <div className="app-main">
        <Header
          title={current.label}
          cases={cases}
          activeCaseId={activeCaseId}
          onCaseChange={setActiveCaseId}
          backendOnline={backendOnline}
        />
        <main className="app-content">
          <ErrorAlert message={error} />
          {activeCaseId == null ? (
            !error && <div className="muted">Loading case list…</div>
          ) : (
            <View key={`${activeView}-${activeCaseId}`} caseId={activeCaseId} activeCase={activeCase} backendOnline={backendOnline} onNavigate={setActiveView} />
          )}
        </main>
      </div>
    </div>
  );
}
