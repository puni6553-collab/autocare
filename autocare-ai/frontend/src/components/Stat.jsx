export default function Stat({ value, label, tone = "" }) {
  return (
    <div className={`stat ${tone ? `tone-${tone}` : ""}`}>
      <div className="value">{value}</div>
      <div className="label">{label}</div>
    </div>
  );
}
