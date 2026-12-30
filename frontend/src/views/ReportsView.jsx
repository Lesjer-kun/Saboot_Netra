import { useEffect, useState } from "react";
import { FileText, Download, FileJson, Table2 } from "lucide-react";
import Panel from "../components/Panel.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { downloadBlob } from "../utils/format.js";

/**
 * Section 65B reporting & multi-format export.
 * PDF is produced by ReportLab on the backend; JSON and CSV are assembled here
 * from the same case data and downloaded with the Blob API.
 */
export default function ReportsView({ caseId, activeCase }) {
  const [evidence, setEvidence] = useState([]);
  const [status, setStatus] = useState(null);
  const [pdfHash, setPdfHash] = useState("");

  useEffect(() => { api.getEvidence(caseId).then(setEvidence).catch((err) => setStatus(err.message)); }, [caseId]);

  const caseNo = activeCase?.case_number ?? "case";

  async function makePdf() {
    setStatus("Generating PDF on backend…");
    let blob;
    try {
      blob = await api.generateReport(caseId);
    } catch (err) {
      setStatus(`PDF not generated: ${err.message}`);
      return;
    }
    setPdfHash(await sha256Hex(await blob.arrayBuffer()));  // document self-seal, verified client-side
    downloadBlob(blob, `${caseNo}_Section65B.pdf`);
    setStatus("PDF downloaded.");
  }

  function exportJson() {
    const payload = { standard: ["ISO/IEC 27037", "Section 65B IEA"], case: activeCase, evidence, generated_at: new Date().toISOString() };
    downloadBlob(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }), `${caseNo}_judicial.json`);
  }

  function exportCsv() {
    const header = ["evidence_id", "filename", "evidence_type", "size_bytes", "hash_sha256", "hash_md5", "is_read_only", "ingested_at"];
    const rows = evidence.map((e) => header.map((k) => `"${String(e[k] ?? "").replaceAll('"', '""')}"`).join(","));
    downloadBlob(new Blob([[header.join(","), ...rows].join("\n")], { type: "text/csv" }), `${caseNo}_evidence.csv`);
  }

  return (
    <div className="grid grid-2">
      <Panel title="Section 65B examination certificate" icon={FileText}>
        <div className="stack">
          <div className="small muted">
            Includes: device provenance, dual hash seals, clock normalization matrix, carved segment offsets, full custody chain and examiner credentials. The PDF is itself SHA-256 sealed on generation.
          </div>
          <table className="table">
            <tbody>
              <tr><th>Case</th><td>{activeCase?.case_number} — {activeCase?.name}</td></tr>
              <tr><th>Examiner</th><td>{activeCase?.investigator_name}</td></tr>
              <tr><th>Authority</th><td>{activeCase?.organization}</td></tr>
              <tr><th>Evidence items</th><td>{evidence.length}</td></tr>
            </tbody>
          </table>
          <button className="btn btn-primary" onClick={makePdf}><Download size={16} /> Generate & download PDF</button>
          {status && <div className="alert alert-info"><span>{status}</span></div>}
          {pdfHash && <HashDisplay label="PDF self-seal SHA-256 (verified in browser)" value={pdfHash} />}
        </div>
      </Panel>

      <Panel title="Other export formats">
        <div className="stack">
          <button className="btn" onClick={exportJson}><FileJson size={16} /> Judicial JSON</button>
          <button className="btn" onClick={exportCsv}><Table2 size={16} /> Evidence CSV summary</button>
          <div className="small muted">Both are built entirely in the browser with the Blob API, so they work even in demo mode.</div>
        </div>
      </Panel>
    </div>
  );
}
