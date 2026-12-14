import { useEffect, useRef, useState } from "react";
import api, { currentUser, errText } from "../../services/api";

export default function Iteration3Assistant() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const [docs, setDocs] = useState([]);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const fileRef = useRef();

  const [meta, setMeta] = useState({
    title: "",
    make: "",
    model: "",
    year: "",
    document_type: "manual",
  });

  async function loadDocs() {
    try {
      const r = await api.get("/api/documents");
      setDocs(r.data);
    } catch (e) {
      setMsg({ type: "error", text: errText(e) });
    }
  }

  useEffect(() => {
    loadDocs();
  }, []);

  async function upload(e) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    Object.entries(meta).forEach(([k, v]) => fd.append(k, v));
    setBusy(true);
    try {
      await api.post("/api/documents", fd);
      setMsg({ type: "success", text: `Ingested "${meta.title || file.name}".` });
      fileRef.current.value = "";
      loadDocs();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  async function ask(e) {
    e.preventDefault();
    setBusy(true);
    setResult(null);
    try {
      const r = await api.post("/api/assistant/query", { question });
      setResult(r.data);
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1>📚 Document-grounded assistant</h1>
      <p className="subtitle">
        Iteration 3 — upload approved manuals, parse → chunk → embed into ChromaDB,
        then ask questions with source citations and abstention.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Ask the assistant</h2>
          <form onSubmit={ask}>
            <label>Your question</label>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. What is the recommended tyre pressure?"
              required
            />
            <button className="btn mt" disabled={busy}>
              {busy ? "Thinking…" : "Ask"}
            </button>
          </form>

          {result && (
            <div className="mt">
              {result.abstained ? (
                <div className="alert warn">
                  ⚠️ Abstained — insufficient evidence in approved documents.
                </div>
              ) : (
                <div className="alert success">✅ Answer grounded in {result.citations.length} source(s).</div>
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
            </div>
          )}
        </div>

        <div className="card">
          {isStaff ? (
            <>
              <h2>Ingest a document</h2>
              <form onSubmit={upload}>
                <label>File (.txt, .md, .pdf)</label>
                <input type="file" ref={fileRef} accept=".txt,.md,.pdf" required />
                <label>Title</label>
                <input value={meta.title} onChange={(e) => setMeta({ ...meta, title: e.target.value })} placeholder="Corolla Owner Manual" />
                <div className="row">
                  <div style={{ flex: 1 }}>
                    <label>Make</label>
                    <input value={meta.make} onChange={(e) => setMeta({ ...meta, make: e.target.value })} placeholder="toyota" />
                  </div>
                  <div style={{ flex: 1 }}>
                    <label>Model</label>
                    <input value={meta.model} onChange={(e) => setMeta({ ...meta, model: e.target.value })} placeholder="corolla" />
                  </div>
                  <div style={{ flex: 1 }}>
                    <label>Year</label>
                    <input value={meta.year} onChange={(e) => setMeta({ ...meta, year: e.target.value })} placeholder="2020" />
                  </div>
                </div>
                <button className="btn mt" disabled={busy}>
                  {busy ? "Ingesting…" : "Upload & index"}
                </button>
              </form>
            </>
          ) : (
            <div className="alert info">
              Document ingestion is staff-only. Ask questions below — the assistant
              answers from approved documents.
            </div>
          )}

          <h2 className="mt">Indexed documents</h2>
          <table>
            <thead>
              <tr><th>Title</th><th>Vehicle</th><th>Chunks</th></tr>
            </thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id}>
                  <td>{d.title}</td>
                  <td className="muted">
                    {[d.make, d.model, d.year].filter(Boolean).join(" ") || "—"}
                  </td>
                  <td><span className="badge blue">{d.chunk_count}</span></td>
                </tr>
              ))}
              {!docs.length && (
                <tr><td colSpan={3} className="muted">No documents yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
