import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AudioLines,
  Mic,
  Square,
  Library,
  SunMoon,
  Copy,
  Download,
  ArrowUpRight,
  FileText,
  Plus,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { api, session, Transcript } from "./services";
import { Recorder } from "./recorder";
import "./style.css";

const time = (seconds: number) =>
  [Math.floor(seconds / 60), Math.floor(seconds % 60)]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
function App() {
  const [page, setPage] = useState("Studio"),
    [state, setState] = useState("Idle"),
    [language, setLanguage] = useState("auto");
  const [final, setCommitted] = useState(""),
    [partial, setPartial] = useState(""),
    [seconds, setSeconds] = useState(0),
    [levels, setLevels] = useState<number[]>([]);
  const [items, setItems] = useState<Transcript[]>([]),
    [entry, setEntry] = useState<Transcript | null>(null),
    [title, setTitle] = useState(""),
    [content, setContent] = useState("");
  const [search, setSearch] = useState(""),
    [statusFilter, setStatusFilter] = useState(""),
    [order, setOrder] = useState("newest"),
    [offset, setOffset] = useState(0);
  const [message, setMessage] = useState(""),
    [days, setDays] = useState(0),
    [loading, setLoading] = useState(true),
    [refresh, setRefresh] = useState(0);
  const [dark, setDark] = useState(localStorage.getItem("theme") === "dark");
  const [createdOn, setCreatedOn] = useState("");
  const recorder = useRef<Recorder | null>(null);
  const busy = ["Recording", "Finalizing", "Connecting"].includes(state);
  useEffect(() => {
    let alive = true;
    session()
      .then((x) => {
        if (alive) setDays(x);
      })
      .catch((e) => {
        if (alive) {
          setLoading(false);
          setMessage(e.message + " Reload to reconnect.");
        }
      });
    return () => {
      alive = false;
      recorder.current?.dispose();
    };
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  useEffect(() => {
    if (!days) return;
    let active = true;
    setLoading(true);
    const params = new URLSearchParams({
      q: search,
      order,
      offset: String(offset),
      limit: "20",
    });
    if (createdOn) params.set("created_on", createdOn);
    if (page === "Studio") {
      params.set("q", "");
      params.set("offset", "0");
      params.set("order", "newest");
      params.delete("created_on");
    }
    if (page !== "Studio" && statusFilter) params.set("status", statusFilter);
    const timer = setTimeout(
      () =>
        api("transcriptions?" + params)
          .then((rows) => {
            if (active) setItems(rows);
          })
          .catch((e) => {
            if (active) setMessage(e.message);
          })
          .finally(() => {
            if (active) setLoading(false);
          }),
      160,
    );
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [days, search, statusFilter, createdOn, order, offset, refresh, page]);
  useEffect(() => {
    if (state !== "Recording") return;
    const start = Date.now();
    const id = setInterval(() => setSeconds((Date.now() - start) / 1000), 200);
    return () => clearInterval(id);
  }, [state]);
  function start() {
    if (busy) return;
    setCommitted("");
    setPartial("");
    setLevels([]);
    setSeconds(0);
    setMessage("");
    recorder.current = new Recorder({
      state: (s) => {
        setState(s);
        if (s === "Saved") {
          setPartial("");
          setRefresh((n) => n + 1);
        }
      },
      words: (s, f) => {
        if (f) {
          setCommitted((old) => (old + " " + s).trim());
          setPartial("");
        } else setPartial(s);
      },
      level: (v) => setLevels((old) => [...old.slice(-95), v]),
      error: setMessage,
    });
    void recorder.current.start(language);
  }
  async function open(row?: Transcript) {
    try {
      const r = row ? await api("transcriptions/" + row.id) : null;
      setEntry(r);
      setTitle(r?.title || "");
      setContent(r?.content || "");
      setPage("Transcript");
      setMessage("");
    } catch (e) {
      setMessage(String(e));
    }
  }
  async function save() {
    try {
      const r = await api(
        "transcriptions" + (entry ? "/" + entry.id : ""),
        entry ? "PATCH" : "POST",
        { title, content, ...(entry ? { version: entry.version } : {}) },
      );
      setEntry(r);
      setRefresh((n) => n + 1);
      setMessage("Changes saved.");
    } catch (e) {
      setMessage(String(e));
    }
  }
  async function remove() {
    if (!entry || !confirm("Delete this transcript and its original segments?"))
      return;
    try {
      await api("transcriptions/" + entry.id, "DELETE");
      setPage("Library");
      setRefresh((n) => n + 1);
      setMessage("Transcript deleted.");
    } catch (e) {
      setMessage(String(e));
    }
  }
  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setMessage("Copied to clipboard.");
    } catch {
      setMessage("Clipboard access was denied.");
    }
  }
  function history(rows: Transcript[]) {
    return (
      <div className="list overflow-hidden">
        {loading ? (
          <p>Loading transcripts…</p>
        ) : rows.length ? (
          rows.map((r) => (
            <button
              className="row"
              key={r.id}
              disabled={busy}
              onClick={() => open(r)}
            >
              <FileText />
              <span>
                <strong>{r.title}</strong>
                <small>{r.content.slice(0, 110) || "No speech captured"}</small>
              </span>
              <small>
                {new Date(r.created_at).toLocaleDateString()} ·{" "}
                {time(r.duration_ms / 1000)} · {r.status}
              </small>
              <ArrowUpRight />
            </button>
          ))
        ) : (
          <p>
            {search || statusFilter
              ? "No matching transcripts."
              : "Your saved transcripts will appear here."}
          </p>
        )}
      </div>
    );
  }
  return (
    <>
      <header>
        <div className="brand">
          <AudioLines /> VoxStream <sup>AI</sup>
        </div>
        <nav>
          {["Studio", "Library"].map((n) => (
            <button
              aria-current={page === n ? "page" : undefined}
              disabled={busy}
              key={n}
              onClick={() => {
                setPage(n);
                setMessage("");
              }}
            >
              {n === "Studio" ? <Mic /> : <Library />}
              {n}
            </button>
          ))}
        </nav>
        <button aria-label="Switch color theme" onClick={() => setDark(!dark)}>
          <SunMoon />
        </button>
      </header>
      <main>
        {message && (
          <div role="status" className="notice">
            {message}{" "}
            {!days && (
              <button onClick={() => location.reload()}>Reconnect</button>
            )}{" "}
            <button onClick={() => setMessage("")}>Dismiss</button>
          </div>
        )}
        {page === "Studio" ? (
          <>
            <h1>
              Recording studio<span>.</span>
            </h1>
            <div className="desk">
              <section className="console">
                <div className="line">
                  <h2>Microphone</h2>
                  <strong role="status">{state}</strong>
                </div>
                <div className="clock">{time(seconds)}</div>
                <svg
                  className="wave"
                  viewBox="0 0 384 60"
                  role="img"
                  aria-label="Live microphone amplitude"
                >
                  <path d="M0 30H384" stroke="currentColor" opacity=".3" />
                  {levels.map((v, i) => (
                    <line
                      key={i}
                      x1={4 * (96 - levels.length + i)}
                      x2={4 * (96 - levels.length + i)}
                      y1={30 - Math.min(28, v * 140)}
                      y2={30 + Math.min(28, v * 140)}
                      stroke="currentColor"
                      strokeWidth="2"
                    />
                  ))}
                </svg>
                <label>
                  Speech language
                  <select
                    value={language}
                    disabled={busy}
                    onChange={(e) => setLanguage(e.target.value)}
                  >
                    <option value="auto">Automatic · Hindi + English</option>
                    <option value="hi">Hindi hint</option>
                    <option value="en">English hint</option>
                  </select>
                </label>
                <button
                  className="primary"
                  disabled={
                    !days || state === "Finalizing" || state === "Connecting"
                  }
                  onClick={() =>
                    state === "Recording" ? recorder.current?.stop() : start()
                  }
                >
                  {state === "Recording" ? <Square /> : <Mic />}
                  {state === "Recording"
                    ? "Stop recording"
                    : state === "Connecting"
                      ? "Connecting…"
                      : state === "Finalizing"
                        ? "Saving…"
                        : "Start recording"}
                </button>
                <small>
                  Starting sends microphone audio to this server. Only
                  transcript text is saved. Get consent from everyone speaking.
                  Anonymous history expires after {days || 7} days. Keep this
                  browser cookie to access it.
                </small>
              </section>
              <section className="sheet">
                <div className="line">
                  <h2>Live transcript</h2>
                  <button
                    disabled={!final && !partial}
                    aria-label="Copy transcript"
                    onClick={() => copy([final, partial].join(" ").trim())}
                  >
                    <Copy />
                  </button>
                </div>
                <div className="paper">
                  {!final && !partial ? (
                    <p className="muted">
                      {state === "Recording"
                        ? "Listening for speech…"
                        : state === "Saved"
                          ? "No speech detected."
                          : "Start recording to see your words here."}
                    </p>
                  ) : (
                    <p>
                      {final} <em>{partial}</em>
                    </p>
                  )}
                </div>
                <small>
                  {state === "Recording"
                    ? "Connected · provisional words appear in italics"
                    : state === "Saved"
                      ? "Saved to your library"
                      : "16 kHz · Mono PCM"}
                </small>
              </section>
            </div>
            <div className="line">
              <h2>Recent transcripts</h2>
              <button disabled={busy} onClick={() => setPage("Library")}>
                View library <ChevronRight />
              </button>
            </div>
            {history(items.slice(0, 3))}
          </>
        ) : page === "Library" ? (
          <>
            <div className="line">
              <h1>
                Library<span>.</span>
              </h1>
              <button onClick={() => open()}>
                <Plus />
                New transcript
              </button>
            </div>
            <div className="filters">
              <input
                aria-label="Search transcripts"
                placeholder="Search transcripts"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setOffset(0);
                }}
              />
              <select
                aria-label="Filter by status"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setOffset(0);
                }}
              >
                <option value="">All statuses</option>
                {["completed", "recording", "interrupted", "failed"].map(
                  (v) => (
                    <option key={v}>{v}</option>
                  ),
                )}
              </select>
              <label className="dateFilter">
                Created on (UTC)
                <input
                  type="date"
                  value={createdOn}
                  onChange={(e) => {
                    setCreatedOn(e.target.value);
                    setOffset(0);
                  }}
                />
              </label>
              <select
                aria-label="Sort transcripts"
                value={order}
                onChange={(e) => {
                  setOrder(e.target.value);
                  setOffset(0);
                }}
              >
                <option value="newest">Newest first</option>
                <option value="oldest">Oldest first</option>
              </select>
            </div>
            {history(items)}
            <div className="pager">
              <button disabled={!offset} onClick={() => setOffset(offset - 20)}>
                <ChevronLeft />
                Previous
              </button>
              <button
                disabled={items.length < 20}
                onClick={() => setOffset(offset + 20)}
              >
                Next
                <ChevronRight />
              </button>
            </div>
          </>
        ) : (
          <>
            <button onClick={() => setPage("Library")}>
              <ChevronLeft />
              Library
            </button>
            <h1>
              {entry ? "Transcript" : "New transcript"}
              <span>.</span>
            </h1>
            <section className="editor">
              {entry && (
                <small>
                  {new Date(entry.created_at).toLocaleString()} · {entry.status}{" "}
                  · {time(entry.duration_ms / 1000)} · {entry.language_hint}
                </small>
              )}
              <label>
                Title
                <input
                  value={title}
                  maxLength={200}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </label>
              <label>
                Transcript
                <textarea
                  rows={12}
                  value={content}
                  maxLength={100000}
                  onChange={(e) => setContent(e.target.value)}
                />
              </label>
              <div className="filters">
                <button
                  className="primary"
                  disabled={!title.trim() || entry?.status === "recording"}
                  onClick={save}
                >
                  Save changes
                </button>
                <button onClick={() => copy(content)}>
                  <Copy />
                  Copy
                </button>
                {entry && (
                  <>
                    <a
                      download
                      href={"/api/v1/transcriptions/" + entry.id + "/export"}
                    >
                      <Download />
                      Export TXT
                    </a>
                    <a
                      download
                      href={
                        "/api/v1/transcriptions/" +
                        entry.id +
                        "/export?format=json"
                      }
                    >
                      JSON
                    </a>
                    {entry.duration_ms > 0 && (
                      <a
                        download
                        href={
                          "/api/v1/transcriptions/" +
                          entry.id +
                          "/export?format=srt"
                        }
                      >
                        Original SRT
                      </a>
                    )}
                    <button
                      disabled={entry.status === "recording"}
                      onClick={remove}
                    >
                      Delete
                    </button>
                  </>
                )}
              </div>
            </section>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
