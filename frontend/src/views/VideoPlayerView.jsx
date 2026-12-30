import { useEffect, useRef, useState } from "react";
import { Video, Eye } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { formatClock, formatDateTime, addSeconds } from "../utils/format.js";

const HUD_COLORS = { Person: "#3b82f6", Vehicle: "#f59e0b", Object: "#22c55e", Motion: "#94a3b8", Face: "#4ade80" };
const WINDOW_SEC = 1.5;  // a detection is drawn while |video time − detection time| < window
const RECORDED_START = "2026-09-13T22:30:00Z";   // OSD start time burnt into the demo stream

/**
 * Forensic video player with an HTML5 Canvas HUD overlay.
 * A <canvas> is absolutely positioned over the <video>; on every animation
 * frame we clear it and draw the bounding boxes near the current time.
 */
export default function VideoPlayerView({ caseId }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [src, setSrc] = useState(null);
  const [evidence, setEvidence] = useState([]);
  const [evidenceId, setEvidenceId] = useState(null);
  const [detections, setDetections] = useState([]);
  const [time, setTime] = useState(0);
  const [offset, setOffset] = useState(330);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getEvidence(caseId)
      .then((list) => { setEvidence(list); setEvidenceId(list[0]?.evidence_id ?? null); })
      .catch((err) => setError(err.message));
  }, [caseId]);

  useEffect(() => {
    if (evidenceId == null) return;
    setError("");
    api.getDetections(evidenceId).then(setDetections).catch((err) => { setDetections([]); setError(err.message); });
  }, [evidenceId]);

  function loadFile(file) {
    if (src) URL.revokeObjectURL(src);
    setSrc(URL.createObjectURL(file));  // Blob URL: the browser streams the local file, nothing is uploaded
  }

  // Draw loop: runs via requestAnimationFrame while the component is mounted.
  useEffect(() => {
    let raf;
    const draw = () => {
      const video = videoRef.current, canvas = canvasRef.current;
      if (video && canvas) {
        if (canvas.width !== video.clientWidth || canvas.height !== video.clientHeight) {
          canvas.width = video.clientWidth; canvas.height = video.clientHeight;
        }
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const t = video.currentTime;
        for (const d of detections) {
          if (Math.abs(d.timestamp_sec - t) > WINDOW_SEC) continue;
          const color = HUD_COLORS[d.label] ?? "#ffffff";
          const x = d.bbox_x * canvas.width, y = d.bbox_y * canvas.height, w = d.bbox_w * canvas.width, h = d.bbox_h * canvas.height;
          ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.strokeRect(x, y, w, h);
          ctx.fillStyle = color; ctx.font = "bold 12px monospace";
          const tag = `${d.label} ${(d.confidence * 100).toFixed(0)}%`;
          ctx.fillRect(x, y - 16, ctx.measureText(tag).width + 8, 16);
          ctx.fillStyle = "#000000"; ctx.fillText(tag, x + 4, y - 4);
        }
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [detections]);

  const seek = (sec) => { if (videoRef.current) { videoRef.current.currentTime = sec; videoRef.current.pause(); } };

  return (
    <div className="grid grid-2" style={{ gridTemplateColumns: "2fr 1fr" }}>
      <Panel title="Forensic player + Canvas HUD" icon={Video}>
        {!src && <FileDropZone accept="video/*" onFile={loadFile} label="Drop a CCTV clip (.mp4 / .webm) to play locally" hint="Playback uses a Blob URL — the file never leaves your machine." />}
        {src && (
          <div className="player-wrap">
            <video ref={videoRef} src={src} controls onTimeUpdate={(e) => setTime(e.target.currentTime)} />
            <canvas ref={canvasRef} className="hud" />
            <div className="osd">
              <span>REC {formatDateTime(addSeconds(RECORDED_START, time))}</span>
              <span style={{ color: "var(--cyan)" }}>MASTER {formatDateTime(addSeconds(RECORDED_START, time + offset))}</span>
              <span className="muted">{formatClock(time)}</span>
            </div>
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <label className="field">Camera Δt offset (s)<input className="input" type="number" style={{ width: 120 }} value={offset} onChange={(e) => setOffset(Number(e.target.value) || 0)} /></label>
          <div className="legend">
            {Object.entries(HUD_COLORS).map(([label, color]) => <span key={label} style={{ color }}>{label}</span>)}
          </div>
          {src && <button className="btn btn-sm" onClick={() => { URL.revokeObjectURL(src); setSrc(null); }}>Change clip</button>}
        </div>
      </Panel>

      <Panel title="AI detections (investigative leads)" icon={Eye}>
        <label className="field" style={{ marginBottom: 10 }}>
          Evidence item
          <select className="input" value={evidenceId ?? ""} onChange={(e) => setEvidenceId(Number(e.target.value))}>
            {evidence.map((e) => <option key={e.evidence_id} value={e.evidence_id}>#{e.evidence_id} · {e.filename}</option>)}
          </select>
        </label>
        <ErrorAlert message={error} />
        <table className="table">
          <thead><tr><th>Time</th><th>Label</th><th>Conf.</th></tr></thead>
          <tbody>
            {detections.map((d) => (
              <tr key={d.detection_id} style={{ cursor: "pointer" }} onClick={() => seek(d.timestamp_sec)}>
                <td className="mono">{formatClock(d.timestamp_sec)}</td>
                <td><Badge tone={toneFor(d.label)}>{d.label}</Badge></td>
                <td>{(d.confidence * 100).toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="small muted" style={{ marginTop: 10 }}>Face boxes are geometric boundaries only — no biometric matching (ISO/IEC 27037 impartiality).</div>
      </Panel>
    </div>
  );
}
