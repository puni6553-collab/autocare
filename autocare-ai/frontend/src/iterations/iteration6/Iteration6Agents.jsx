import { useEffect, useState } from "react";
import {
  Bot,
  CalendarClock,
  CheckSquare,
  ListTodo,
  PackageCheck,
  Play,
  Users,
} from "lucide-react";
import api, { errText } from "../../services/api";
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  PageHeader,
  Skeleton,
  useToast,
} from "../../components";

export default function Iteration6Agents() {
  const toast = useToast();
  const [agents, setAgents] = useState([]);
  const [requests, setRequests] = useState([]);
  const [concern, setConcern] = useState("");
  const [requestId, setRequestId] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get("/api/assistant/agents"),
      api.get("/api/service-requests"),
    ])
      .then(([a, r]) => {
        setAgents(a.data);
        setRequests(r.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  async function run(e) {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      const payload = requestId
        ? { request_id: Number(requestId), concern: concern || undefined }
        : { concern };
      const r = await api.post("/api/assistant/proposal", payload);
      setResult(r.data);
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  const p = result?.proposal;

  return (
    <div>
      <PageHeader
        icon={Users}
        title="Multi-agent service proposals"
        description="A LangGraph workflow coordinates specialist agents into a structured proposal — checklist, parts, and slots. Agents propose; the backend validates every step."
      />

      <div className="grid two">
        <div>
          <Card title="Run the workflow" icon={Play}>
            <form onSubmit={run}>
              <label htmlFor="ag-request">From a service request (optional)</label>
              <select
                id="ag-request"
                value={requestId}
                onChange={(e) => setRequestId(e.target.value)}
              >
                <option value="">— free-text concern —</option>
                {requests.map((r) => (
                  <option key={r.id} value={r.id}>
                    #{r.id}: {r.description.slice(0, 60)}
                  </option>
                ))}
              </select>
              <label htmlFor="ag-concern">Concern</label>
              <textarea
                id="ag-concern"
                value={concern}
                onChange={(e) => setConcern(e.target.value)}
                placeholder="e.g. Grinding noise when braking, or: routine check before a road trip"
                required={!requestId}
              />
              <Button className="mt" disabled={busy} loading={busy}>
                {busy ? "Agents working…" : "Run agents"}
              </Button>
            </form>
          </Card>

          <Card className="mt" title="Agent team" icon={Bot}>
            {loading ? (
              <Skeleton height={16} />
            ) : (
              <div className="table-wrap">
                <table>
                  <tbody>
                    {agents.map((a) => (
                      <tr key={a.name}>
                        <td>
                          <Badge tone="blue">{a.name}</Badge>
                        </td>
                        <td className="muted">{a.role}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        <Card title="Structured proposal" icon={CheckSquare}>
          {!result && !busy && (
            <EmptyState
              icon={Users}
              title="No proposal yet"
              hint="Run the workflow to assemble a checklist, parts list, and open slots."
            />
          )}
          {busy && (
            <div>
              <Skeleton height={16} width="60%" />
              <div style={{ height: 12 }} />
              <Skeleton height={14} />
              <div style={{ height: 8 }} />
              <Skeleton height={14} width="85%" />
              <div style={{ height: 8 }} />
              <Skeleton height={14} width="70%" />
            </div>
          )}
          {result && (
            <>
              {result.escalation_required ? (
                <Alert type="error">
                  <strong>Escalation required</strong> — severity{" "}
                  <strong>{result.safety.severity}</strong>. A human advisor must
                  review before any booking or advice.
                  <div className="mt">{result.proposal.message}</div>
                </Alert>
              ) : (
                <Alert type="success">
                  Proposal assembled by{" "}
                  <span className="mono">{p.agents_run.join(" → ")}</span>
                </Alert>
              )}

              {p.summary && <div className="answer-box">{p.summary}</div>}

              {!result.escalation_required && (
                <>
                  <h2 className="mt">
                    <CheckSquare size={15} style={{ verticalAlign: "-2px" }} />{" "}
                    Checklist
                  </h2>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Task</th>
                          <th>Source</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(p.checklist || []).map((c, i) => (
                          <tr key={i}>
                            <td>{c.task}</td>
                            <td>
                              <Badge>{c.source}</Badge>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <h2 className="mt">
                    <PackageCheck
                      size={15}
                      style={{ verticalAlign: "-2px" }}
                    />{" "}
                    Parts checked
                  </h2>
                  <div className="row">
                    {(p.parts || []).length === 0 && (
                      <span className="muted text-sm">
                        No matching parts in catalogue.
                      </span>
                    )}
                    {(p.parts || []).map((part) => (
                      <Badge key={part.part_number} tone={part.in_stock ? "green" : "red"}>
                        {part.part_number} · stock {part.stock_qty}
                      </Badge>
                    ))}
                  </div>

                  <h2 className="mt">
                    <CalendarClock
                      size={15}
                      style={{ verticalAlign: "-2px" }}
                    />{" "}
                    Proposed slots
                  </h2>
                  <div className="row">
                    {(p.proposed_slots || []).length === 0 && (
                      <span className="muted text-sm">No open slots found.</span>
                    )}
                    {(p.proposed_slots || []).map((s, i) => (
                      <Badge key={i} tone="blue">
                        {new Date(s.starts_at).toLocaleString()}
                      </Badge>
                    ))}
                  </div>

                  {(p.follow_up_questions || []).length > 0 && (
                    <>
                      <h2 className="mt">
                        <ListTodo
                          size={15}
                          style={{ verticalAlign: "-2px" }}
                        />{" "}
                        Follow-up questions
                      </h2>
                      <ul className="muted text-sm" style={{ paddingLeft: 18 }}>
                        {p.follow_up_questions.map((q, i) => (
                          <li key={i} style={{ marginBottom: 5 }}>
                            {q}
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                </>
              )}

              <p className="hint">{p.disclaimer}</p>
              <details className="dev">
                <summary>Developer details — raw workflow trace</summary>
                <pre className="json">{JSON.stringify(result, null, 2)}</pre>
              </details>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
