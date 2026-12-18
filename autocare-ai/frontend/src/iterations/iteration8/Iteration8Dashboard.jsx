import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  FileText,
  Package,
  PlayCircle,
  Sparkles,
  Star,
  TestTube2,
} from "lucide-react";
import api, { errText } from "../../services/api";
import {
  Badge,
  BarChart,
  Button,
  Card,
  DonutChart,
  EmptyState,
  PageHeader,
  Skeleton,
  StarRating,
  Stat,
  useToast,
} from "../../components";

export default function Iteration8Dashboard() {
  const toast = useToast();
  const [summary, setSummary] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [evals, setEvals] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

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
      toast.push("error", errText(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function tellStory() {
    setBusy(true);
    try {
      const r = await api.post("/api/dashboard/narrative");
      setNarrative(r.data);
      toast.push("success", "Narrative generated.");
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  async function runEval(kind) {
    setBusy(true);
    try {
      const r = await api.post(`/api/evaluations/run?kind=${kind}`);
      toast.push("success", `Evaluation complete — score ${r.data.score}`);
      load();
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  const stats = summary
    ? [
        { label: "Service requests", value: summary.service_requests, tone: "" },
        { label: "Open requests", value: summary.open_requests, tone: "amber" },
        { label: "Appointments", value: summary.appointments, tone: "" },
        {
          label: "Confirmed",
          value: summary.confirmed_appointments,
          tone: "green",
        },
        {
          label: "Open escalations",
          value: summary.open_escalations,
          tone: summary.open_escalations > 0 ? "red" : "green",
        },
        {
          label: "Low-stock parts",
          value: summary.low_stock_parts,
          tone: summary.low_stock_parts > 0 ? "amber" : "green",
        },
        { label: "Service records", value: summary.service_records, tone: "" },
        { label: "Ratings", value: summary.ratings ?? 0, tone: "" },
        {
          label: "Avg rating",
          value: summary.avg_rating != null ? summary.avg_rating : "—",
          tone: summary.avg_rating ? "green" : "",
        },
        { label: "Audit events", value: summary.audit_events, tone: "" },
      ]
    : [];

  return (
    <div>
      <PageHeader
        icon={BarChart3}
        title="Manager dashboard"
        description="Operational KPIs, data-grounded narrative summaries, evaluation runs, and audit visibility — all from live backend metrics."
        actions={
          <>
            <Button
              onClick={tellStory}
              disabled={busy}
              loading={busy}
              variant="ghost"
            >
              <Sparkles />
              Generate narrative
            </Button>
            <Button
              onClick={() => runEval("all")}
              disabled={busy}
              loading={busy}
            >
              <PlayCircle />
              Run all evals
            </Button>
          </>
        }
      />

      <div className="grid four">
        {loading
          ? Array.from({ length: 8 }).map((_, i) => (
              <div className="stat" key={i}>
                <Skeleton height={30} width="50%" />
                <div style={{ height: 8 }} />
                <Skeleton height={13} width="70%" />
              </div>
            ))
          : stats.map((s) => <Stat key={s.label} {...s} />)}
      </div>

      <div className="grid two mt">
        <Card title="Narrative summary" icon={FileText}>
          {!narrative && !busy && (
            <p className="muted text-sm">
              Generate a plain-language summary of today’s operation, grounded
              strictly in backend metrics.
            </p>
          )}
          {narrative && (
            <div className="answer-box">
              <div className="muted text-xs" style={{ marginBottom: 8 }}>
                source: <Badge tone={narrative.source === "llm" ? "violet" : "blue"}>
                  {narrative.source}
                </Badge>
              </div>
              {narrative.narrative}
            </div>
          )}

          <h2 className="mt">Appointments by status</h2>
          {metrics ? (
            <DonutChart data={metrics.appointments_by_status} />
          ) : (
            <Skeleton height={148} />
          )}

          <h2 className="mt">Requests by category</h2>
          {metrics ? (
            <BarChart data={metrics.requests_by_category} tone="amber" />
          ) : (
            <Skeleton height={90} />
          )}
        </Card>

        <div>
          <Card title="Evaluations" icon={TestTube2}>
            <div className="row">
              <Button
                size="sm"
                variant="ghost"
                disabled={busy}
                onClick={() => runEval("rag")}
              >
                RAG only
              </Button>
              <Button
                size="sm"
                variant="ghost"
                disabled={busy}
                onClick={() => runEval("agent")}
              >
                Agents only
              </Button>
              <span className="muted text-xs">
                offline scoring · no API key needed
              </span>
            </div>

            <div className="table-wrap mt">
              <table>
                <thead>
                  <tr>
                    <th>Run</th>
                    <th>Kind</th>
                    <th>Score</th>
                    <th>When</th>
                  </tr>
                </thead>
                <tbody>
                  {loading &&
                    Array.from({ length: 3 }).map((_, i) => (
                      <tr key={i}>
                        <td colSpan={4}>
                          <Skeleton height={14} />
                        </td>
                      </tr>
                    ))}
                  {evals.map((e) => (
                    <tr key={e.id}>
                      <td className="mono">{e.id}</td>
                      <td>
                        <Badge tone="blue">{e.kind}</Badge>
                      </td>
                      <td>
                        <Badge
                          tone={
                            e.score >= 0.7
                              ? "green"
                              : e.score >= 0.4
                                ? "amber"
                                : "red"
                          }
                        >
                          {e.score}
                        </Badge>
                      </td>
                      <td className="muted text-sm">
                        {new Date(e.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                  {!loading && !evals.length && (
                    <tr>
                      <td colSpan={4}>
                        <EmptyState
                          icon={TestTube2}
                          title="No evaluation runs"
                          hint="Run the suite to score RAG and agent outputs."
                        />
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>

          <Card
            className="mt"
            title="Stock alerts"
            icon={Package}
            action={
              <Badge tone={metrics?.stock_alerts?.length ? "red" : "green"}>
                {metrics?.stock_alerts?.length ?? 0}
              </Badge>
            }
          >
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Part</th>
                    <th>Qty</th>
                    <th>Reorder at</th>
                  </tr>
                </thead>
                <tbody>
                  {metrics?.stock_alerts?.map((p) => (
                    <tr key={p.part_number}>
                      <td>
                        {p.name}
                        <div className="mono muted text-xs">{p.part_number}</div>
                      </td>
                      <td>
                        <Badge tone="red">{p.stock_qty}</Badge>
                      </td>
                      <td className="muted">{p.reorder_level}</td>
                    </tr>
                  ))}
                  {metrics && !metrics.stock_alerts.length && (
                    <tr>
                      <td colSpan={3}>
                        <EmptyState
                          icon={Activity}
                          title="All stock healthy"
                          hint="Nothing is below its reorder level."
                        />
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>

          <Card
            className="mt"
            title="Recent ratings"
            icon={Star}
            action={
              <Badge tone={summary?.ratings ? "amber" : "blue"}>
                {summary?.ratings ?? 0}
              </Badge>
            }
          >
            {metrics?.recent_ratings?.length ? (
              <ul className="rating-list">
                {metrics.recent_ratings.map((r) => (
                  <li key={`${r.request_id}-${r.created_at}`}>
                    <div className="rating-head">
                      <StarRating value={r.rating} caption={r.comment} />
                      <span className="muted text-xs">
                        request #{r.request_id}
                      </span>
                    </div>
                    {r.comment && (
                      <div className="rating-comment">{r.comment}</div>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState
                icon={Star}
                title="No ratings yet"
                hint="Customers rate service requests once they are completed."
              />
            )}
          </Card>
        </div>
      </div>

      {evals[0] && (
        <details className="dev mt">
          <summary>Developer details — latest evaluation payload</summary>
          <pre className="json">{JSON.stringify(evals[0].results, null, 2)}</pre>
        </details>
      )}
    </div>
  );
}
