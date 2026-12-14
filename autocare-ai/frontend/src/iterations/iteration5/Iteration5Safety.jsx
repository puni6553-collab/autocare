import { useEffect, useState } from "react";
import { Gavel, ListChecks, ShieldAlert, ShieldCheck } from "lucide-react";
import api, { currentUser, errText } from "../../services/api";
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

export default function Iteration5Safety() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const toast = useToast();
  const [rules, setRules] = useState([]);
  const [escalations, setEscalations] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [lastAssessment, setLastAssessment] = useState(null);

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
      toast.push("error", errText(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function assess(id) {
    try {
      const r = await api.post(`/api/service-requests/${id}/assess`);
      const a = r.data;
      setLastAssessment(a);
      if (a.escalation_status === "open") {
        toast.push(
          "error",
          `Red flag (${a.severity}): ${a.customer_message}`,
          9000
        );
      } else {
        toast.push("success", `Request #${id}: no configured red flags matched.`);
      }
      load();
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  async function resolve(id) {
    try {
      await api.post(`/api/safety/escalations/${id}/resolve`, {
        resolution: "resolved",
        customer_message: "Reviewed by a human advisor — contact arranged.",
      });
      toast.push("success", `Escalation #${id} resolved.`);
      load();
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  return (
    <div>
      <PageHeader
        icon={ShieldCheck}
        title="Safety red-flag system"
        description="Deterministic rules run before any AI response. High-risk symptoms escalate to a human advisor — model output can never override them."
      />

      {lastAssessment && lastAssessment.escalation_status === "open" && (
        <Alert type="error">
          <strong>Escalation raised ({lastAssessment.severity}).</strong>{" "}
          {lastAssessment.customer_message}
        </Alert>
      )}

      <div className="grid two">
        <Card title="Configured rules" icon={ListChecks}>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rule</th>
                  <th>Severity</th>
                </tr>
              </thead>
              <tbody>
                {loading &&
                  Array.from({ length: 4 }).map((_, i) => (
                    <tr key={i}>
                      <td colSpan={2}>
                        <Skeleton height={14} />
                      </td>
                    </tr>
                  ))}
                {rules.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <span className="bold">{r.label}</span>
                      <div className="muted mono text-xs">
                        {r.keywords.slice(0, 3).join(" · ")}…
                      </div>
                    </td>
                    <td>
                      <Badge tone={r.severity === "critical" ? "red" : "amber"}>
                        {r.severity}
                      </Badge>
                    </td>
                  </tr>
                ))}
                {!loading && !rules.length && (
                  <tr>
                    <td colSpan={2}>
                      <EmptyState
                        icon={ShieldAlert}
                        title="No rules configured"
                        hint="Rules are seeded by the backend."
                      />
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <p className="hint">
            Rules must be reviewed by qualified automotive professionals before
            real-world use.
          </p>
        </Card>

        <Card title="Run an assessment" icon={Gavel}>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Concern</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {loading &&
                  Array.from({ length: 3 }).map((_, i) => (
                    <tr key={i}>
                      <td colSpan={3}>
                        <Skeleton height={14} />
                      </td>
                    </tr>
                  ))}
                {requests.map((r) => (
                  <tr key={r.id}>
                    <td className="mono">{r.id}</td>
                    <td style={{ maxWidth: 320 }} className="muted">
                      {r.description.slice(0, 90)}
                    </td>
                    <td>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={() => assess(r.id)}
                      >
                        Assess
                      </Button>
                    </td>
                  </tr>
                ))}
                {!loading && !requests.length && (
                  <tr>
                    <td colSpan={3}>
                      <EmptyState
                        icon={ShieldCheck}
                        title="No requests to assess"
                        hint="Submit a service request first."
                      />
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {isStaff && (
        <Card
          className="mt"
          title="Escalation queue"
          icon={ShieldAlert}
          action={<Badge tone={escalations.length ? "red" : "green"}>{escalations.length} open</Badge>}
        >
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Assessment</th>
                  <th>Severity</th>
                  <th>Matched rules</th>
                  <th>Customer message</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {escalations.map(({ assessment: a, request }) => (
                  <tr key={a.id}>
                    <td>
                      <span className="mono bold">#{a.id}</span>
                      <div className="muted text-xs">
                        request #{request.id}:{" "}
                        {request.description?.slice(0, 60)}
                      </div>
                    </td>
                    <td>
                      <Badge tone={a.severity === "critical" ? "red" : "amber"}>
                        {a.severity}
                      </Badge>
                    </td>
                    <td className="mono text-xs">{a.matched_rules.join(", ")}</td>
                    <td style={{ maxWidth: 340 }} className="muted">
                      {a.customer_message}
                    </td>
                    <td>
                      <Button
                        size="sm"
                        variant="success"
                        onClick={() => resolve(a.id)}
                      >
                        Resolve
                      </Button>
                    </td>
                  </tr>
                ))}
                {!escalations.length && (
                  <tr>
                    <td colSpan={5}>
                      <EmptyState
                        icon={ShieldCheck}
                        title="Queue clear"
                        hint="No open escalations — all assessments reviewed."
                      />
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
