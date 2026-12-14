import { Inbox } from "lucide-react";

export function Spinner({ label }) {
  return (
    <span className="row" style={{ gap: 8 }}>
      <span className="spinner" aria-hidden="true" />
      {label && <span className="muted text-sm">{label}</span>}
    </span>
  );
}

export function Skeleton({ height = 18, width = "100%", className = "" }) {
  return <div className={`skeleton ${className}`} style={{ height, width }} aria-hidden="true" />;
}

export function CardSkeleton({ rows = 3 }) {
  return (
    <div className="card" aria-busy="true">
      <Skeleton height={20} width="40%" />
      <div style={{ height: 14 }} />
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} style={{ marginBottom: 10 }}>
          <Skeleton height={13} width={`${90 - i * 12}%`} />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, hint }) {
  return (
    <div className="empty">
      <Icon aria-hidden="true" />
      <div className="empty-title">{title}</div>
      {hint && <div className="empty-hint">{hint}</div>}
    </div>
  );
}
