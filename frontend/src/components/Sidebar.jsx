import { Eye } from "lucide-react";

/** Left navigation. Receives the NAV_ITEMS list from App.jsx. */
export default function Sidebar({ items, activeId, onSelect }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark"><Eye size={20} /></div>
        <div>
          <div className="brand-title">Saboot Netra</div>
          <div className="brand-sub">सबूत नेत्र · Evidence Eye</div>
        </div>
      </div>

      <nav className="nav">
        {items.map(({ id, label, icon: Icon }) => (
          <button key={id} className={`nav-btn ${id === activeId ? "active" : ""}`} onClick={() => onSelect(id)}>
            <Icon size={18} />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="nav-footer">
        ISO/IEC 27037 · Section 65B IEA<br />
        Dual SHA-256 + MD5 · Chained custody
      </div>
    </aside>
  );
}
