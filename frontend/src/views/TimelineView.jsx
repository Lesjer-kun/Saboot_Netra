import { useEffect, useMemo, useState } from "react";
import { Clock, Camera } from "lucide-react";
import Panel from "../components/Panel.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import ErrorAlert from "../components/ErrorAlert.jsx";
import { api } from "../services/api.js";
import { addSeconds, formatDateTime, formatOffset } from "../utils/format.js";

/**
 * Multi-camera clock normalization.
 * Normalized Time = Original Time + clock_offset_seconds (original never changes).
 * Each camera is a horizontal track; events are dots positioned by time.
 */
export default function TimelineView({ caseId }) {
  const [cameras, setCameras] = useState([]);
  const [events, setEvents] = useState([]);
  const [normalized, setNormalized] = useState(true);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getTimeline(caseId)
      .then(({ cameras, events }) => { setCameras(cameras); setEvents(events); })
      .catch((err) => setError(err.message));
  }, [caseId]);

  async function setOffset(cameraId, value) {
    const seconds = Number(value) || 0;
    setCameras((list) => list.map((c) => (c.camera_id === cameraId ? { ...c, clock_offset_seconds: seconds } : c)));
    await api.updateCameraOffset(cameraId, seconds).catch((err) => setError(err.message));
  }

  // Compute the displayed time for each event (original or normalized).
  const placed = useMemo(() => {
    return events.map((ev) => {
      const cam = cameras.find((c) => c.camera_id === ev.camera_id);
      const offset = cam?.clock_offset_seconds ?? 0;
      const normalized_timestamp = addSeconds(ev.original_timestamp, offset);
      return { ...ev, normalized_timestamp, shown: normalized ? normalized_timestamp : ev.original_timestamp };
    });
  }, [events, cameras, normalized]);

  const times = placed.map((e) => new Date(e.shown).getTime());
  const min = times.length ? Math.min(...times) : Date.now();
  const max = times.length ? Math.max(...times) : min;
  const span = Math.max(max - min, 60_000);
  const pct = (iso) => `${((new Date(iso).getTime() - min) / span) * 90 + 5}%`;

  // Nothing to draw if the timeline could not be loaded.
  if (error && !cameras.length) return <ErrorAlert message={error} />;

  return (
    <>
      <ErrorAlert message={error} />
      <div className="grid grid-2">
        <Panel title="Camera clock offsets" icon={Camera}>
          <table className="table">
            <thead><tr><th>Camera</th><th>Res / FPS</th><th>Δt offset (s)</th><th>Applied</th></tr></thead>
            <tbody>
              {cameras.map((c) => (
                <tr key={c.camera_id}>
                  <td><strong>{c.name}</strong><div className="muted small">ch {c.channel_number}</div></td>
                  <td className="muted">{c.resolution} · {c.fps} fps</td>
                  <td><input className="input" type="number" style={{ width: 110 }} value={c.clock_offset_seconds} onChange={(e) => setOffset(c.camera_id, e.target.value)} /></td>
                  <td><Badge tone={c.clock_offset_seconds === 0 ? "muted" : "amber"}>{formatOffset(c.clock_offset_seconds)}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="small muted" style={{ marginTop: 10 }}>Δt = True incident time (NTP anchor) − CCTV OSD time. Edits are logged to the custody ledger by the backend.</div>
        </Panel>

        <Panel title="Selected event">
          {selected ? (
            <div className="stack">
              <div><Badge tone={toneFor(selected.type)}>{selected.type}</Badge> <strong>{selected.label}</strong></div>
              <div className="hash-box"><div className="hash-label">Original OSD timestamp (untouched)</div><div className="mono">{formatDateTime(selected.original_timestamp)}</div></div>
              <div className="hash-box"><div className="hash-label">Normalized master timestamp</div><div className="mono" style={{ color: "var(--cyan)" }}>{formatDateTime(selected.normalized_timestamp)}</div></div>
            </div>
          ) : <div className="muted small">Click a dot on the timeline to compare its original and normalized timestamps.</div>}
        </Panel>
      </div>

      <Panel title="Master incident timeline" icon={Clock}
        actions={<button className={`btn btn-sm ${normalized ? "btn-primary" : ""}`} onClick={() => setNormalized((v) => !v)}>{normalized ? "Showing normalized" : "Showing original OSD"}</button>}>
        <div className="ruler">
          {[0, 0.25, 0.5, 0.75, 1].map((f) => (
            <span key={f} style={{ left: `${f * 90 + 5}%` }}>{new Date(min + f * span).toISOString().slice(11, 19)}</span>
          ))}
        </div>
        {cameras.map((cam) => (
          <div className="track" key={cam.camera_id}>
            <div className="track-label">{cam.name}</div>
            {placed.filter((e) => e.camera_id === cam.camera_id).map((e) => (
              <div
                key={e.event_id}
                className="track-event"
                title={`${e.label} @ ${formatDateTime(e.shown)}`}
                style={{ left: pct(e.shown), background: `var(--${toneFor(e.type)})`, color: `var(--${toneFor(e.type)})` }}
                onClick={() => setSelected(e)}
              />
            ))}
          </div>
        ))}
        <div className="legend" style={{ marginTop: 8 }}>
          <span style={{ color: "var(--cyan)" }}>Person</span>
          <span style={{ color: "var(--amber)" }}>Vehicle</span>
          <span style={{ color: "var(--purple)" }}>Motion</span>
        </div>
      </Panel>
    </>
  );
}
