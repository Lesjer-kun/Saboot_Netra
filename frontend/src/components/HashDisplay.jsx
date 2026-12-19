/** Shows a labelled hash in monospace; highlights mismatch when `compare` differs. */
export default function HashDisplay({ label, value, compare }) {
  const mismatch = compare !== undefined && value && compare && value !== compare;
  return (
    <div className="hash-box" style={mismatch ? { borderColor: "var(--crimson)" } : undefined}>
      <div className="hash-label">{label}</div>
      <div className="mono" style={{ color: mismatch ? "var(--crimson)" : "inherit" }}>{value || "—"}</div>
    </div>
  );
}
