export default function Card({ title, icon: Icon, sub, action, className = "", children }) {
  return (
    <section className={`card ${className}`}>
      {(title || action) && (
        <div className="card-head">
          <h2>
            {Icon && <Icon aria-hidden="true" />}
            {title}
          </h2>
          {action}
        </div>
      )}
      {sub && <p className="card-sub">{sub}</p>}
      {children}
    </section>
  );
}
