/** Small pill. tone = cyan | amber | emerald | purple | mint | crimson | muted */
export default function Badge({ tone = "muted", children }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

/** Maps AI labels and statuses to the HUD colour legend used across the app. */
export function toneFor(label) {
  switch ((label || "").toLowerCase()) {
    case "person": return "cyan";
    case "vehicle": return "amber";
    case "object": case "weapon": case "recovered": case "active": case "high": return "emerald";
    case "motion": case "medium": return "purple";
    case "face": return "mint";
    case "corrupted block": case "closed": case "tampered": return "crimson";
    case "partially recoverable": return "amber";
    default: return "muted";
  }
}
