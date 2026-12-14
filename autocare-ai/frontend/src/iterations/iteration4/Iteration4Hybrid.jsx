import { useState } from "react";
import { Layers, Search, Sparkles } from "lucide-react";
import api, { errText } from "../../services/api";
import {
  Alert,
  Badge,
  Button,
  Card,
  PageHeader,
  useToast,
} from "../../components";

export default function Iteration4Hybrid() {
  const toast = useToast();
  const [form, setForm] = useState({
    question: "",
    make: "",
    model: "",
    year: "",
    use_rerank: false,
  });
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  async function ask(e) {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      const payload = {
        question: form.question,
        make: form.make || null,
        model: form.model || null,
        year: form.year ? Number(form.year) : null,
        use_rerank: form.use_rerank,
      };
      const r = await api.post("/api/assistant/hybrid-query", payload);
      setResult(r.data);
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        icon={Layers}
        title="Hybrid search"
        description="Keyword (BM25) and semantic retrieval fused with reciprocal-rank fusion — filter by vehicle, optionally rerank, and cite every source."
      />

      <div className="grid two">
        <Card title="Run a hybrid query" icon={Search}>
          <form onSubmit={ask}>
            <label htmlFor="hq">Question</label>
            <textarea
              id="hq"
              value={form.question}
              onChange={(e) => setForm({ ...form, question: e.target.value })}
              placeholder="e.g. What brake fluid specification is required?"
              required
            />
            <div className="row">
              <div className="col">
                <label htmlFor="hq-make">Make filter</label>
                <input
                  id="hq-make"
                  value={form.make}
                  onChange={(e) => setForm({ ...form, make: e.target.value })}
                  placeholder="toyota"
                />
              </div>
              <div className="col">
                <label htmlFor="hq-model">Model filter</label>
                <input
                  id="hq-model"
                  value={form.model}
                  onChange={(e) => setForm({ ...form, model: e.target.value })}
                  placeholder="corolla"
                />
              </div>
              <div className="col">
                <label htmlFor="hq-year">Year</label>
                <input
                  id="hq-year"
                  value={form.year}
                  onChange={(e) => setForm({ ...form, year: e.target.value })}
                  placeholder="2020"
                />
              </div>
            </div>
            <label className="plain row" style={{ marginTop: 14 }}>
              <input
                type="checkbox"
                checked={form.use_rerank}
                onChange={(e) =>
                  setForm({ ...form, use_rerank: e.target.checked })
                }
              />
              Use LLM reranking for higher precision
            </label>
            <Button className="mt" disabled={busy} loading={busy}>
              {busy ? "Searching…" : "Run hybrid search"}
              {!busy && <Sparkles />}
            </Button>
          </form>
        </Card>

        <Card title="Fused evidence" icon={Layers}>
          {!result && (
            <p className="muted">
              Run a query to see keyword and semantic results fused together.
            </p>
          )}
          {result && (
            <>
              <div className="row mb">
                <Badge tone="blue">mode: {result.mode}</Badge>
                <Badge>retrieved: {result.retrieved}</Badge>
                {result.abstained ? (
                  <Badge tone="amber">abstained</Badge>
                ) : (
                  <Badge tone="green">grounded</Badge>
                )}
              </div>
              {result.abstained && (
                <Alert type="warn">
                  Insufficient fused evidence — the assistant abstained instead
                  of guessing.
                </Alert>
              )}
              {!result.abstained && (
                <div className="answer-box">{result.answer}</div>
              )}
              {result.citations.map((c) => (
                <div className="citation" key={c.index}>
                  <strong>
                    [{c.index}] {c.title}
                  </strong>
                  {c.section ? <span className="muted"> — {c.section}</span> : null}
                  <div className="muted text-sm">{c.snippet.slice(0, 180)}…</div>
                </div>
              ))}
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
