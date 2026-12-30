import { useEffect, useState } from "react";
import { HardDrive, Fingerprint } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import Badge from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { hexDump, identifyVendor } from "../utils/signatures.js";

/**
 * Hardware & proprietary filesystem inspector.
 * Reads only the first 256 bytes of a chosen file (File.slice) and matches
 * magic bytes locally, exactly like backend/app/parsers/device_identifier.py.
 */
export default function AdaptersView() {
  const [adapters, setAdapters] = useState([]);
  const [header, setHeader] = useState(null);
  const [result, setResult] = useState(null);
  const [fileName, setFileName] = useState("");

  const [error, setError] = useState("");

  useEffect(() => { api.getAdapters().then(setAdapters).catch((err) => setError(err.message)); }, []);

  async function inspect(file) {
    const bytes = new Uint8Array(await file.slice(0, 256).arrayBuffer());
    setFileName(file.name);
    setHeader(bytes);
    setResult(identifyVendor(bytes));
  }

  return (
    <>
      <ErrorAlert message={error} />
      <Panel title="Registered vendor adapters" icon={HardDrive}>
        <table className="table">
          <thead><tr><th>Vendor</th><th>Filesystem</th><th>Magic bytes</th><th>Codecs</th><th>Notes</th></tr></thead>
          <tbody>
            {adapters.map((a) => (
              <tr key={a.id}>
                <td><strong>{a.vendor}</strong></td>
                <td><Badge tone="cyan">{a.filesystem}</Badge></td>
                <td className="mono">{a.magic}</td>
                <td>{a.codecs}</td>
                <td className="muted">{a.details}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <div className="grid grid-2">
        <Panel title="Identify a disk dump / clip" icon={Fingerprint}>
          <FileDropZone onFile={inspect} label="Drop .img / .raw / .bin / .dav / .mp4 to inspect its header" hint="Only the first 256 bytes are read — the original file is never modified." />
          {header && (
            <div className="stack" style={{ marginTop: 14 }}>
              <div className="row">
                <span className="muted">File:</span> <span className="mono">{fileName}</span>
              </div>
              {result ? (
                <div className="alert alert-ok">
                  <span>
                    <strong>{result.vendor}</strong> detected · filesystem <strong>{result.filesystem}</strong> · magic at offset 0x{result.offset.toString(16).padStart(4, "0")}
                  </span>
                </div>
              ) : (
                <div className="alert alert-info"><span>No proprietary magic bytes found in the header — routed to the Generic ISO-BMFF / AVI / MKV fallback parser.</span></div>
              )}
            </div>
          )}
        </Panel>

        <Panel title="Header hex dump">
          {header ? <pre className="hexdump">{hexDump(header)}</pre> : <div className="muted small">Select a file to view its raw header bytes.</div>}
        </Panel>
      </div>
    </>
  );
}
