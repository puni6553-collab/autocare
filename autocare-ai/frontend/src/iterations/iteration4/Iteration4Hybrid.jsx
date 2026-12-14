import { useState } from "react";
import api, { errText } from "../../services/api";

export default function Iteration4Hybrid() {
  const [form, setForm] = useState({
    question: "",
    make: "",
    model: "",
    year: "",
    use_rerank: false,
  });
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  async function ask(e) {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    setMsg(null);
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
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1>⚡ Hybrid RAG (BM25 + vector)</h1>
      <p className="subtitle">
        Iteration 4 — keyword + semantic retrieval with reciprocal-rank fusion,
        vehicle metadata filters, optional reranking, and abstention.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Hybrid query</h2>
          <form onSubmit={ask}>
            <label>Question</label>
            <textarea
              value={form.question}
              onChange={(e) => setForm({ ...form, question: e.target.value })}
              placeholder="e.g. What brake fluid specification is required?"
              required
            />
            <div className="row">
              <div style={{ flex: 1 }}>
                <label>Make filter</label>
                <input value={form.make} onChange={(e) => setForm({ ...form, make: e.target.value })} placeholder="toyota" />
              </div>
              <div style={{ flex: 1 }}>
                <label>Model filter</label>
                <input value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })} placeholder="corolla" />
              </div>
              <div style={{ flex: 1 }}>
                <label>Year</label>
                <input value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} placeholder="2020" />
              </div>
            </div>
            <label className="row" style={{ textTransform: "none" }}>
              <input
                type="checkbox"
                style={{ width: "auto" }}
                checked={form.use_rerank}
                onChange={(e) => setForm({ ...form, use_rerank: e.target.checked })}
              />
              Use LLM reranking
            </label>
            <button className="btn mt" disabled={busy}>
              {busy ? "Searching…" : "Run hybrid search"}
            </button>
          </form>
        </div>

        <div className="card">
          <h2>Result</h2>
          {!result && <p className="muted">Run a query to see fused evidence.</p>}
          {result && (
            <>
              <div className="row mb">
                <span className="badge blue">mode: {result.mode}</span>
                <span className="badge">retrieved: {result.retrieved}</span>
                {result.abstained ? (
                  <span className="badge amber">abstained</span>
                ) : (
                  <span className="badge green">grounded</span>
                )}
              </div>
              {result.abstained && (
                <div className="alert warn">
                  Insufficient fused evidence — the assistant abstained instead of guessing.
                </div>
              )}
              <div className="card" style={{ background: "var(--panel2)" }}>
                <p style={{ whiteSpace: "pre-wrap", margin: 0 }}>{result.answer}</p>
              </div>
              {result.citations.map((c) => (
                <div className="citation" key={c.index}>
                  <strong>[{c.index}] {c.title}</strong>
                  {c.section ? <span className="muted"> — {c.section}</span> : null}
                  <div className="muted">{c.snippet.slice(0, 180)}…</div>
                </div>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
