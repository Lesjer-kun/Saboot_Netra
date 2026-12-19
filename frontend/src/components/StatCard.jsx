/** Big-number tile for the dashboard accuracy HUD. */
export default function StatCard({ label, value, hint, color = "cyan" }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value" style={{ color: `var(--${color})` }}>{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}
