import { useEffect, useRef, useState } from "react";
import { BookOpen, FileUp, MessageSquareText, Send } from "lucide-react";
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

export default function Iteration3Assistant() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const toast = useToast();
  const [docs, setDocs] = useState([]);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [loadingDocs, setLoadingDocs] = useState(true);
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
      toast.push("error", errText(e));
    } finally {
      setLoadingDocs(false);
    }
  }

  useEffect(() => {
    loadDocs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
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
      toast.push("success", `Indexed "${meta.title || file.name}".`);
      fileRef.current.value = "";
      setMeta({ ...meta, title: "" });
      loadDocs();
    } catch (err) {
      toast.push("error", errText(err));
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
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        icon={BookOpen}
        title="AI assistant"
        description="Ask questions about approved vehicle manuals. Every answer is grounded in indexed documents — with citations, or an honest abstention."
      />

      <div className="grid two">
        <Card title="Ask the assistant" icon={MessageSquareText}>
          <form onSubmit={ask}>
            <label htmlFor="q">Your question</label>
            <textarea
              id="q"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. What is the recommended tyre pressure for a 2020 Corolla?"
              required
            />
            <Button className="mt" disabled={busy} loading={busy}>
              {busy ? "Searching manuals…" : "Ask"}
              {!busy && <Send />}
            </Button>
          </form>

          {result && (
            <div className="mt">
              {result.abstained ? (
                <Alert type="warn">
                  <strong>Not enough evidence.</strong> The assistant abstained
                  rather than guessing — try rephrasing or ingesting a relevant
                  manual.
                </Alert>
              ) : (
                <Alert type="success">
                  Answer grounded in {result.citations.length} source
                  {result.citations.length === 1 ? "" : "s"}.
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
            </div>
          )}
        </Card>

        <div>
          <Card title="Knowledge base" icon={FileUp}>
            {isStaff ? (
              <form onSubmit={upload}>
                <label htmlFor="doc-file">File (.txt, .md, .pdf)</label>
                <input
                  id="doc-file"
                  type="file"
                  ref={fileRef}
                  accept=".txt,.md,.pdf"
                  required
                />
                <label htmlFor="doc-title">Title</label>
                <input
                  id="doc-title"
                  value={meta.title}
                  onChange={(e) => setMeta({ ...meta, title: e.target.value })}
                  placeholder="Corolla Owner Manual"
                />
                <div className="row">
                  <div className="col">
                    <label htmlFor="doc-make">Make</label>
                    <input
                      id="doc-make"
                      value={meta.make}
                      onChange={(e) => setMeta({ ...meta, make: e.target.value })}
                      placeholder="toyota"
                    />
                  </div>
                  <div className="col">
                    <label htmlFor="doc-model">Model</label>
                    <input
                      id="doc-model"
                      value={meta.model}
                      onChange={(e) =>
                        setMeta({ ...meta, model: e.target.value })
                      }
                      placeholder="corolla"
                    />
                  </div>
                  <div className="col">
                    <label htmlFor="doc-year">Year</label>
                    <input
                      id="doc-year"
                      value={meta.year}
                      onChange={(e) => setMeta({ ...meta, year: e.target.value })}
                      placeholder="2020"
                    />
                  </div>
                </div>
                <Button className="mt" disabled={busy} loading={busy}>
                  {busy ? "Indexing…" : "Upload & index"}
                </Button>
              </form>
            ) : (
              <Alert type="info">
                Document ingestion is staff-only. Ask questions below — the
                assistant answers only from approved documents.
              </Alert>
            )}
          </Card>

          <Card className="mt" title="Indexed documents" icon={BookOpen}>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Vehicle</th>
                    <th>Chunks</th>
                  </tr>
                </thead>
                <tbody>
                  {loadingDocs &&
                    Array.from({ length: 3 }).map((_, i) => (
                      <tr key={i}>
                        <td colSpan={3}>
                          <Skeleton height={14} />
                        </td>
                      </tr>
                    ))}
                  {docs.map((d) => (
                    <tr key={d.id}>
                      <td className="bold">{d.title}</td>
                      <td className="muted">
                        {[d.make, d.model, d.year].filter(Boolean).join(" ") ||
                          "—"}
                      </td>
                      <td>
                        <Badge tone="blue">{d.chunk_count}</Badge>
                      </td>
                    </tr>
                  ))}
                  {!loadingDocs && !docs.length && (
                    <tr>
                      <td colSpan={3}>
                        <EmptyState
                          icon={FileUp}
                          title="No documents indexed"
                          hint="Staff can upload manuals to ground the assistant."
                        />
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
