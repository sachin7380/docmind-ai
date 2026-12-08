import { useCallback, useEffect, useRef, useState } from "react";
import { API_URL, ask, checkHealth, listDocuments, search, uploadDocument } from "./api.js";

const GITHUB_URL = import.meta.env.VITE_GITHUB_URL;
const SAMPLE_FILENAME = "sample-handbook.txt";
const SAMPLE_QUESTIONS = [
  "How many days of paid leave do new employees get?",
  "What is the remote work policy?",
  "How much is the annual learning budget?",
  "What is the notice period after probation?",
];
const ACCEPTED = ".pdf,.docx,.txt";

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

// Turn "[Document ID: 1, Chunk ID: 4]" citations into small badges, and **bold** into <strong>
function AnswerText({ text }) {
  const parts = text.split(/(\[Document ID:\s*\d+,\s*Chunk ID:\s*\d+\])/g);
  return (
    <div className="answer-text">
      {parts.map((part, i) => {
        const cite = part.match(/\[Document ID:\s*(\d+),\s*Chunk ID:\s*(\d+)\]/);
        if (cite) {
          return (
            <span key={i} className="cite" title={`Document ${cite[1]}, chunk ${cite[2]}`}>
              doc {cite[1]} · chunk {cite[2]}
            </span>
          );
        }
        return part.split(/(\*\*[^*]+\*\*)/g).map((seg, j) =>
          seg.startsWith("**") && seg.endsWith("**") ? (
            <strong key={`${i}-${j}`}>{seg.slice(2, -2)}</strong>
          ) : (
            <span key={`${i}-${j}`}>{seg}</span>
          )
        );
      })}
    </div>
  );
}

function SourceCard({ source, rank }) {
  const [open, setOpen] = useState(false);
  const similarity = Math.max(0, Math.round((1 - source.distance) * 100));
  return (
    <li className="source">
      <button className="source-head" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="source-rank">{rank}</span>
        <span className="source-name">{source.filename}</span>
        <span className="source-meta">doc {source.document_id} · chunk {source.chunk_id}</span>
        <span className="source-score" title="Cosine similarity">{similarity}% match</span>
        <span className="chevron">{open ? "−" : "+"}</span>
      </button>
      <p className={`source-body ${open ? "open" : ""}`}>{source.content}</p>
    </li>
  );
}

function ServerStatus({ status }) {
  const labels = {
    checking: "Connecting to server…",
    waking: "Waking the server up. Free hosting sleeps when idle, so this can take up to a minute.",
    online: "Server online",
    offline: "Server unreachable. Please refresh in a minute.",
  };
  return (
    <div className={`status status-${status}`} role="status">
      <span className="dot" />
      {labels[status]}
    </div>
  );
}

export default function App() {
  const [serverStatus, setServerStatus] = useState("checking");
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [mode, setMode] = useState("ask");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const fileInput = useRef(null);

  const refreshDocuments = useCallback(async () => {
    try {
      setDocuments(await listDocuments());
    } catch {
      /* status banner already covers connectivity */
    }
  }, []);

  // Free hosting sleeps when idle: keep pinging /health until it wakes up
  useEffect(() => {
    let cancelled = false;
    const started = Date.now();
    const slowTimer = setTimeout(() => !cancelled && setServerStatus((s) => (s === "checking" ? "waking" : s)), 3000);

    async function poll() {
      while (!cancelled && Date.now() - started < 150000) {
        try {
          await checkHealth();
          if (cancelled) return;
          setServerStatus("online");
          refreshDocuments();
          return;
        } catch {
          await new Promise((r) => setTimeout(r, 4000));
        }
      }
      if (!cancelled) setServerStatus("offline");
    }
    poll();
    return () => {
      cancelled = true;
      clearTimeout(slowTimer);
    };
  }, [refreshDocuments]);

  async function handleUpload(file) {
    if (!file) return;
    setUploading(true);
    setUploadMessage(null);
    try {
      const doc = await uploadDocument(file);
      setUploadMessage({ type: "ok", text: `Indexed "${doc.filename}" into ${doc.total_chunks} chunks.` });
      await refreshDocuments();
    } catch (e) {
      setUploadMessage({ type: "error", text: e.message });
    } finally {
      setUploading(false);
    }
  }

  async function addSample() {
    const response = await fetch(`/${SAMPLE_FILENAME}`);
    const blob = await response.blob();
    await handleUpload(new File([blob], SAMPLE_FILENAME, { type: "text/plain" }));
  }

  async function submit(text = question) {
    const q = text.trim();
    if (!q || loading) return;
    setQuestion(q);
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(mode === "ask" ? { mode, ...(await ask(q)) } : { mode, ...(await search(q)) });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const hasSample = documents.some((d) => d.filename === SAMPLE_FILENAME);
  const online = serverStatus === "online";

  return (
    <div className="page">
      <header className="header">
        <div className="brand">
          <div className="logo">D</div>
          <div>
            <h1>DocMind AI</h1>
            <p className="tagline">Ask questions about your documents. Answers come only from what you upload, with sources.</p>
          </div>
        </div>
        <nav className="links">
          <a href={`${API_URL}/docs`} target="_blank" rel="noreferrer">API docs</a>
          {GITHUB_URL && <a href={GITHUB_URL} target="_blank" rel="noreferrer" className="link-primary">GitHub</a>}
        </nav>
      </header>

      <ServerStatus status={serverStatus} />

      <section className="how">
        <div><b>1. Upload</b> a PDF, DOCX or TXT file</div>
        <div><b>2. Index</b>: split into chunks, embedded with Gemini, stored in pgvector</div>
        <div><b>3. Ask</b>: the closest chunks are retrieved and Gemini answers from them only</div>
      </section>

      <main className="grid">
        <aside className="panel">
          <h2>Documents</h2>

          <div
            className={`dropzone ${dragging ? "dragging" : ""} ${!online || uploading ? "disabled" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => { e.preventDefault(); setDragging(false); if (online) handleUpload(e.dataTransfer.files[0]); }}
            onClick={() => online && !uploading && fileInput.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && online && fileInput.current?.click()}
          >
            <input
              ref={fileInput}
              type="file"
              accept={ACCEPTED}
              hidden
              onChange={(e) => { handleUpload(e.target.files[0]); e.target.value = ""; }}
            />
            {uploading ? (
              <><span className="spinner" /> Processing and embedding…</>
            ) : (
              <><strong>Drop a file here</strong> or click to browse<small>PDF, DOCX or TXT · max 5 MB</small></>
            )}
          </div>

          {!hasSample && (
            <button className="btn-secondary full" onClick={addSample} disabled={!online || uploading}>
              Use the sample employee handbook
            </button>
          )}

          {uploadMessage && <p className={`notice ${uploadMessage.type}`}>{uploadMessage.text}</p>}

          <ul className="doc-list">
            {documents.length === 0 && online && <li className="empty">No documents yet. Upload one or use the sample.</li>}
            {documents.map((d) => (
              <li key={d.id}>
                <span className="doc-icon">{d.filename.split(".").pop().toUpperCase()}</span>
                <div className="doc-info">
                  <span className="doc-name" title={d.filename}>{d.filename}</span>
                  <span className="doc-meta">#{d.id} · {formatBytes(d.size_bytes)} · {d.total_chunks} chunks</span>
                </div>
              </li>
            ))}
          </ul>
          <p className="privacy">This is a public demo: anyone visiting can see uploaded documents. Don't upload anything private.</p>
        </aside>

        <section className="panel main-panel">
          <div className="tabs" role="tablist">
            <button role="tab" aria-selected={mode === "ask"} className={mode === "ask" ? "active" : ""} onClick={() => { setMode("ask"); setResult(null); }}>
              Ask AI
            </button>
            <button role="tab" aria-selected={mode === "search"} className={mode === "search" ? "active" : ""} onClick={() => { setMode("search"); setResult(null); }}>
              Semantic search
            </button>
          </div>

          <form className="ask-form" onSubmit={(e) => { e.preventDefault(); submit(); }}>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } }}
              placeholder={mode === "ask" ? "Ask a question about your documents…" : "Search by meaning, not just keywords…"}
              rows={3}
              maxLength={1000}
            />
            <button className="btn-primary" type="submit" disabled={!online || loading || !question.trim()}>
              {loading ? <span className="spinner light" /> : mode === "ask" ? "Ask" : "Search"}
            </button>
          </form>

          {hasSample && (
            <div className="suggestions">
              <span>Try:</span>
              {SAMPLE_QUESTIONS.map((q) => (
                <button key={q} className="chip" onClick={() => submit(q)} disabled={!online || loading}>{q}</button>
              ))}
            </div>
          )}

          {error && <p className="notice error">{error}</p>}

          {loading && (
            <div className="skeleton">
              <div /><div /><div />
            </div>
          )}

          {result?.mode === "ask" && (
            <div className="result">
              <h3>Answer</h3>
              <AnswerText text={result.answer} />
              {result.sources.length > 0 && (
                <>
                  <h3>Sources used</h3>
                  <ol className="sources">
                    {result.sources.map((s, i) => <SourceCard key={s.chunk_id} source={s} rank={i + 1} />)}
                  </ol>
                </>
              )}
            </div>
          )}

          {result?.mode === "search" && (
            <div className="result">
              <h3>{result.total_results} closest chunks</h3>
              <ol className="sources">
                {result.results.map((s, i) => <SourceCard key={s.chunk_id} source={s} rank={i + 1} />)}
              </ol>
            </div>
          )}
        </section>
      </main>

      <footer className="footer">
        Built with FastAPI · PostgreSQL + pgvector (HNSW) · Gemini embeddings and LLM · React
      </footer>
    </div>
  );
}
