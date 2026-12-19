/** Card with an optional icon title and right-side actions. */
export default function Panel({ title, icon: Icon, actions, children, className = "" }) {
  return (
    <section className={`panel ${className}`}>
      {(title || actions) && (
        <div className="panel-head">
          <div className="panel-title">
            {Icon && <Icon size={18} />}
            <span>{title}</span>
          </div>
          {actions && <div className="row">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}
