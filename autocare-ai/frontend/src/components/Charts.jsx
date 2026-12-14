const PALETTE = ["#4f8cff", "#35d0a5", "#9d7bff", "#ffb454", "#ff5d73", "#66738f"];

export function DonutChart({ data, size = 148, thickness = 16 }) {
  const entries = Object.entries(data || {}).filter(([, v]) => v > 0);
  const total = entries.reduce((sum, [, v]) => sum + v, 0);

  if (!total) {
    return <p className="muted text-sm">No data yet.</p>;
  }

  const r = (size - thickness) / 2;
  const c = 2 * Math.PI * r;
  let offset = 0;

  return (
    <div className="donut-wrap">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label="Distribution chart">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--bg-soft)"
          strokeWidth={thickness}
        />
        {entries.map(([label, value], i) => {
          const frac = value / total;
          const dash = frac * c;
          const el = (
            <circle
              key={label}
              cx={size / 2}
              cy={size / 2}
              r={r}
              fill="none"
              stroke={PALETTE[i % PALETTE.length]}
              strokeWidth={thickness}
              strokeDasharray={`${dash} ${c - dash}`}
              strokeDashoffset={-offset}
              strokeLinecap="butt"
              transform={`rotate(-90 ${size / 2} ${size / 2})`}
            />
          );
          offset += dash;
          return el;
        })}
        <text
          x="50%"
          y="49%"
          textAnchor="middle"
          dominantBaseline="middle"
          fill="var(--text)"
          fontSize="26"
          fontWeight="750"
        >
          {total}
        </text>
        <text x="50%" y="64%" textAnchor="middle" fill="var(--muted)" fontSize="11">
          total
        </text>
      </svg>
      <ul className="donut-legend">
        {entries.map(([label, value], i) => (
          <li key={label}>
            <span className="swatch" style={{ background: PALETTE[i % PALETTE.length] }} />
            <span>{label}</span>
            <span className="lg-val">{value}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

const TONES = ["", "teal", "amber", "violet"];

export function BarChart({ data, tone = "", max: fixedMax }) {
  const entries = Object.entries(data || {});
  if (!entries.length) return <p className="muted text-sm">No data yet.</p>;

  const max = fixedMax || Math.max(...entries.map(([, v]) => v), 1);

  return (
    <div className="bar-chart">
      {entries.map(([label, value], i) => (
        <div className="bar-row" key={label}>
          <span className="bar-label" title={label}>
            {label}
          </span>
          <div className="bar-track">
            <div
              className={`bar-fill ${tone || TONES[i % TONES.length]}`}
              style={{ width: `${Math.max((value / max) * 100, 2)}%` }}
            />
          </div>
          <span className="bar-val">{value}</span>
        </div>
      ))}
    </div>
  );
}
