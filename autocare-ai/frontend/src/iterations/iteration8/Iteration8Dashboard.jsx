import { useEffect, useState } from "react";
import api, { errText } from "../../services/api";

export default function Iteration8Dashboard() {
  const [summary, setSummary] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [evals, setEvals] = useState([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  async function load() {
    try {
      const [s, m, e] = await Promise.all([
        api.get("/api/dashboard/summary"),
        api.get("/api/dashboard/metrics"),
        api.get("/api/evaluations"),
      ]);
      setSummary(s.data);
      setMetrics(m.data);
      setEvals(e.data);
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function tellStory() {
    setBusy(true);
    try {
      const r = await api.post("/api/dashboard/narrative");
      setNarrative(r.data);
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  async function runEval(kind) {
    setBusy(true);
    try {
      const r = await api.post(`/api/evaluations/run?kind=${kind}`);
      setMsg({ type: "success", text: `Evaluation complete — score ${r.data.score}` });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  const stats = summary
    ? [
        ["Requests", summary.service_requests],
        ["Open requests", summary.open_requests],
        ["Appointments", summary.appointments],
        ["Confirmed", summary.confirmed_appointments],
        ["Escalations", summary.open_escalations],
        ["Low stock", summary.low_stock_parts],
        ["Service records", summary.service_records],
        ["Audit events", summary.audit_events],
      ]
    : [];

  return (
    <div>
      <h1>📊 Manager dashboard</h1>
      <p className="subtitle">
        Iteration 8 — operational metrics, data-grounded narrative summaries,
        RAG/agent evaluation runs, and audit visibility.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid three">
        {stats.map(([label, value]) => (
          <div className="stat" key={label}>
            <div className="value">{value}</div>
            <div className="label">{label}</div>
          </div>
        ))}
      </div>

      <div className="grid two mt">
        <div className="card">
          <h2>Narrative summary</h2>
          <button className="btn" onClick={tellStory} disabled={busy}>
            {busy ? "Working…" : "Generate narrative"}
          </button>
          {narrative && (
            <div className="alert info mt">
              <div className="muted" style={{ fontSize: 11, marginBottom: 6 }}>
                source: {narrative.source}
              </div>
              {narrative.narrative}
            </div>
          )}

          <h2 className="mt">Appointments by status</h2>
          <div className="row">
            {metrics &&
              Object.entries(metrics.appointments_by_status).map(([k, v]) => (
                <span key={k} className="badge blue">{k}: {v}</span>
              ))}
            {metrics && !Object.keys(metrics.appointments_by_status).length && (
              <span className="muted">None yet.</span>
            )}
          </div>

          <h2 className="mt">Requests by category</h2>
          <div className="row">
            {metrics &&
              Object.entries(metrics.requests_by_category).map(([k, v]) => (
                <span key={k} className="badge amber">{k}: {v}</span>
              ))}
          </div>
        </div>

        <div className="card">
          <h2>Evaluation</h2>
          <div className="row">
            <button className="btn" disabled={busy} onClick={() => runEval("all")}>
              Run all evals
            </button>
            <button className="btn ghost" disabled={busy} onClick={() => runEval("rag")}>
              RAG only
            </button>
            <button className="btn ghost" disabled={busy} onClick={() => runEval("agent")}>
              Agents only
            </button>
          </div>

          <table className="mt">
            <thead>
              <tr><th>Run</th><th>Kind</th><th>Score</th><th>When</th></tr>
            </thead>
            <tbody>
              {evals.map((e) => (
                <tr key={e.id}>
                  <td>{e.id}</td>
                  <td><span className="badge blue">{e.kind}</span></td>
                  <td>
                    <span className={`badge ${e.score >= 0.7 ? "green" : e.score >= 0.4 ? "amber" : "red"}`}>
                      {e.score}
                    </span>
                  </td>
                  <td className="muted">{new Date(e.created_at).toLocaleString()}</td>
                </tr>
              ))}
              {!evals.length && (
                <tr><td colSpan={4} className="muted">No evaluation runs yet.</td></tr>
              )}
            </tbody>
          </table>

          <h2 className="mt">Stock alerts</h2>
          <table>
            <thead><tr><th>Part</th><th>Qty</th><th>Reorder at</th></tr></thead>
            <tbody>
              {metrics?.stock_alerts?.map((p) => (
                <tr key={p.part_number}>
                  <td>{p.name}</td>
                  <td><span className="badge red">{p.stock_qty}</span></td>
                  <td className="muted">{p.reorder_level}</td>
                </tr>
              ))}
              {metrics && !metrics.stock_alerts.length && (
                <tr><td colSpan={3} className="muted">All stock healthy.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {evals[0] && (
        <div className="card mt">
          <h2>Latest evaluation detail</h2>
          <pre className="json">{JSON.stringify(evals[0].results, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
