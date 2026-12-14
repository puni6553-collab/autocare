import { useEffect, useState } from "react";
import api, { errText } from "../../services/api";

export default function Iteration6Agents() {
  const [agents, setAgents] = useState([]);
  const [requests, setRequests] = useState([]);
  const [concern, setConcern] = useState("");
  const [requestId, setRequestId] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    api.get("/api/assistant/agents").then((r) => setAgents(r.data)).catch(() => {});
    api.get("/api/service-requests").then((r) => setRequests(r.data)).catch(() => {});
  }, []);

  async function run(e) {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    setMsg(null);
    try {
      const payload = requestId
        ? { request_id: Number(requestId), concern: concern || undefined }
        : { concern };
      const r = await api.post("/api/assistant/proposal", payload);
      setResult(r.data);
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  const p = result?.proposal;

  return (
    <div>
      <h1>🤝 Multi-agent service coordination</h1>
      <p className="subtitle">
        Iteration 6 — LangGraph workflow: Safety → Intake → Documentation →
        Maintenance → Parts → Scheduling → Coordinator. Agents only propose;
        the backend validates.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Run the workflow</h2>
          <form onSubmit={run}>
            <label>From a service request (optional)</label>
            <select value={requestId} onChange={(e) => setRequestId(e.target.value)}>
              <option value="">— free-text concern —</option>
              {requests.map((r) => (
                <option key={r.id} value={r.id}>
                  #{r.id}: {r.description.slice(0, 60)}
                </option>
              ))}
            </select>
            <label>Concern</label>
            <textarea
              value={concern}
              onChange={(e) => setConcern(e.target.value)}
              placeholder="e.g. Grinding noise when braking, or: routine check before a road trip"
              required={!requestId}
            />
            <button className="btn mt" disabled={busy}>
              {busy ? "Agents working…" : "Run agents"}
            </button>
          </form>

          <h2 className="mt">Agent team</h2>
          <table>
            <tbody>
              {agents.map((a) => (
                <tr key={a.name}>
                  <td><span className="badge blue">{a.name}</span></td>
                  <td className="muted">{a.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h2>Structured proposal</h2>
          {!result && <p className="muted">Run the workflow to see the proposal.</p>}
          {result && (
            <>
              {result.escalation_required ? (
                <div className="alert error">
                  🔴 <strong>Escalation required</strong> — severity{" "}
                  <strong>{result.safety.severity}</strong>. Human advisor review
                  before any booking or advice.
                  <div className="mt">{result.proposal.message}</div>
                </div>
              ) : (
                <div className="alert success">
                  ✅ Proposal assembled by {p.agents_run.join(" → ")}
                </div>
              )}

              {p.summary && (
                <div className="card mb" style={{ background: "var(--panel2)" }}>
                  <p style={{ margin: 0 }}>{p.summary}</p>
                </div>
              )}

              {!result.escalation_required && (
                <>
                  <h2>Checklist</h2>
                  <table>
                    <thead><tr><th>Task</th><th>Source</th></tr></thead>
                    <tbody>
                      {(p.checklist || []).map((c, i) => (
                        <tr key={i}>
                          <td>{c.task}</td>
                          <td className="muted">{c.source}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  <h2 className="mt">Parts checked</h2>
                  <div className="row">
                    {(p.parts || []).length === 0 && (
                      <span className="muted">No matching parts in catalogue.</span>
                    )}
                    {(p.parts || []).map((part) => (
                      <span
                        key={part.part_number}
                        className={`badge ${part.in_stock ? "green" : "red"}`}
                      >
                        {part.part_number} · stock {part.stock_qty}
                      </span>
                    ))}
                  </div>

                  <h2 className="mt">Proposed slots</h2>
                  <div className="row">
                    {(p.proposed_slots || []).length === 0 && (
                      <span className="muted">No open slots found.</span>
                    )}
                    {(p.proposed_slots || []).map((s, i) => (
                      <span key={i} className="badge blue">
                        {new Date(s.starts_at).toLocaleString()}
                      </span>
                    ))}
                  </div>

                  {(p.follow_up_questions || []).length > 0 && (
                    <>
                      <h2 className="mt">Follow-up questions</h2>
                      <ul className="muted">
                        {p.follow_up_questions.map((q, i) => (
                          <li key={i}>{q}</li>
                        ))}
                      </ul>
                    </>
                  )}
                </>
              )}

              <p className="muted" style={{ fontSize: 12 }}>
                {p.disclaimer}
              </p>
              <details>
                <summary className="muted">Raw trace / JSON</summary>
                <pre className="json">{JSON.stringify(result, null, 2)}</pre>
              </details>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
