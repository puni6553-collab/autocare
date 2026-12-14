import { useEffect, useState } from "react";
import api, { currentUser, errText } from "../../services/api";

export default function Iteration5Safety() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const [rules, setRules] = useState([]);
  const [escalations, setEscalations] = useState([]);
  const [requests, setRequests] = useState([]);
  const [msg, setMsg] = useState(null);

  async function load() {
    try {
      const [r, req] = await Promise.all([
        api.get("/api/safety/rules"),
        api.get("/api/service-requests"),
      ]);
      setRules(r.data);
      setRequests(req.data);
      if (isStaff) {
        const e = await api.get("/api/safety/escalations");
        setEscalations(e.data);
      }
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function assess(id) {
    try {
      const r = await api.post(`/api/service-requests/${id}/assess`);
      const a = r.data;
      if (a.escalation_status === "open") {
        setMsg({
          type: "error",
          text: `🔴 RED FLAG (${a.severity}): ${a.customer_message}`,
        });
      } else {
        setMsg({ type: "success", text: "✅ No configured red flags matched." });
      }
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  async function resolve(id) {
    try {
      await api.post(`/api/safety/escalations/${id}/resolve`, {
        resolution: "resolved",
        customer_message: "Reviewed by a human advisor — contact arranged.",
      });
      setMsg({ type: "success", text: "Escalation resolved." });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  return (
    <div>
      <h1>🛑 Safety red-flag system</h1>
      <p className="subtitle">
        Iteration 5 — deterministic rules run BEFORE any LLM. High-risk symptoms
        escalate to a human advisor; LLM output never overrides these rules.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Configured rules</h2>
          <table>
            <thead>
              <tr><th>Rule</th><th>Severity</th></tr>
            </thead>
            <tbody>
              {rules.map((r) => (
                <tr key={r.id}>
                  <td>
                    {r.label}
                    <div className="muted mono" style={{ fontSize: 11 }}>
                      {r.keywords.slice(0, 3).join(" · ")}…
                    </div>
                  </td>
                  <td>
                    <span className={`badge ${r.severity === "critical" ? "red" : "amber"}`}>
                      {r.severity}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted" style={{ fontSize: 12 }}>
            Rules must be reviewed by qualified automotive professionals before
            real-world use.
          </p>
        </div>

        <div className="card">
          <h2>Run an assessment</h2>
          <table>
            <thead>
              <tr><th>#</th><th>Concern</th><th></th></tr>
            </thead>
            <tbody>
              {requests.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td style={{ maxWidth: 320 }}>{r.description.slice(0, 90)}</td>
                  <td>
                    <button className="btn small danger" onClick={() => assess(r.id)}>
                      Assess
                    </button>
                  </td>
                </tr>
              ))}
              {!requests.length && (
                <tr><td colSpan={3} className="muted">No requests to assess.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {isStaff && (
        <div className="card mt">
          <h2>Escalation queue (staff)</h2>
          <table>
            <thead>
              <tr>
                <th>Assessment</th><th>Severity</th><th>Rules</th>
                <th>Customer message</th><th></th>
              </tr>
            </thead>
            <tbody>
              {escalations.map(({ assessment: a, request }) => (
                <tr key={a.id}>
                  <td>
                    #{a.id}
                    <div className="muted" style={{ fontSize: 12 }}>
                      request #{request.id}: {request.description?.slice(0, 60)}
                    </div>
                  </td>
                  <td><span className="badge red">{a.severity}</span></td>
                  <td className="mono">{a.matched_rules.join(", ")}</td>
                  <td style={{ maxWidth: 340 }} className="muted">{a.customer_message}</td>
                  <td>
                    <button className="btn small success" onClick={() => resolve(a.id)}>
                      Resolve
                    </button>
                  </td>
                </tr>
              ))}
              {!escalations.length && (
                <tr><td colSpan={5} className="muted">No open escalations. 🎉</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
