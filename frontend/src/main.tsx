import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Diagram from "./Dependencies";
import {
  Aperture,
  LayoutGrid,
  Files,
  Network,
  MessagesSquare,
  Bug,
  GitCommitHorizontal,
  Plus,
  ChevronRight,
  ArrowUpRight,
  Search,
  FolderGit2,
  FileCode2,
} from "lucide-react";
import "@xyflow/react/dist/style.css";
import "./style.css";

type Repo = {
  id: string;
  name: string;
  status: string;
  url: string | null;
  local_path: string;
};
type FileInfo = {
  id: string;
  relative_path: string;
  language: string;
  line_count: number;
};
type SymbolInfo = {
  id: string;
  name: string;
  type: string;
  file_path: string;
  start_line: number;
  end_line: number;
  code_snippet: string;
};
type Change = {
  revision: string;
  date: string;
  path: string;
  author: string;
  subject: string;
};
type Link = {
  source_name: string;
  target_name: string;
  relationship: string;
  confidence: number;
  source_path: string;
  target_path: string;
};
type Stats = {
  total_files: number;
  supported_files: number;
  total_entities: number;
  total_relationships: number;
  commits: number;
  languages: Record<string, number>;
  warnings: string[];
  reuse?: string;
};
type Result = {
  answer: string;
  relevant_entities: SymbolInfo[];
  relationships: Link[];
  retrieval_metadata: { retrieval_time_ms: number; generation_time_ms: number };
  candidates: (SymbolInfo & {
    reason: string;
    line: number;
    changes: Change[];
    line_commit?: string;
    line_author?: string;
    source_line?: string;
    history_warning?: string;
  })[];
  explanation: string;
  warning?: string;
};
const tabs = [
  "Overview",
  "Source explorer",
  "Ask RepoLens",
  "Knowledge graph",
  "Investigate error",
  "Git history",
];
const icons = [
  LayoutGrid,
  Files,
  MessagesSquare,
  Network,
  Bug,
  GitCommitHorizontal,
];
async function api<T>(path: string, data?: unknown): Promise<T> {
  const response = await fetch(
    "/api" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!response.ok) throw Error(JSON.stringify((await response.json()).detail));
  return response.json();
}

function App() {
  const [repos, list] = useState<Repo[]>([]),
    [id, select] = useState(""),
    [tab, go] = useState(0);
  const [source, input] = useState(""),
    [adding, add] = useState(false),
    [error, fail] = useState(""),
    [pending, busy] = useState(false);
  const [status, setStatus] = useState(""),
    [stats, update] = useState<Stats>(),
    [files, setFiles] = useState<FileInfo[]>([]);
  const [focus, jump] = useState({ path: "", line: 1 }),
    [center, setCenter] = useState("");
  const repo = repos.find((r) => r.id === id),
    base = "/repositories/" + id;
  function choose(next: string) {
    fail("");
    select(next);
    go(0);
    setFiles([]);
    setStatus("");
    update(undefined);
    jump({ path: "", line: 1 });
    setCenter("");
    add(false);
  }
  useEffect(() => {
    api<Repo[]>("/repositories")
      .then((rows) => {
        list(rows);
        if (rows.length) choose(rows[0].id);
      })
      .catch((e) => fail(String(e)));
  }, []);
  useEffect(() => {
    if (!id) return;
    let active = true,
      timer: number;
    async function poll() {
      try {
        const r = await api<{ status: string; stats: Stats; error: string }>(
          base + "/status",
        );
        if (!active) return;
        if (r.stats.reuse) {
          list(await api<Repo[]>("/repositories"));
          choose(r.stats.reuse);
          return;
        }
        setStatus(r.status);
        update(r.stats);
        if (r.error) fail(r.error);
        else if (r.status === "completed") {
          const rows = await api<FileInfo[]>(base + "/files");
          if (active) setFiles(rows);
        } else timer = window.setTimeout(poll, 900);
      } catch (e) {
        if (active) fail(String(e));
      }
    }
    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [id]);
  async function submit(force = false) {
    busy(true);
    fail("");
    try {
      const value = force ? repo?.url || repo?.local_path || "" : source.trim();
      const r = await api<Repo>("/repositories/import?force=" + force, {
        source: value,
        source_type: value.startsWith("https://") ? "github" : "local",
      });
      list(await api<Repo[]>("/repositories"));
      choose(r.id);
      input("");
    } catch (e) {
      fail(String(e));
    } finally {
      busy(false);
    }
  }
  function open(path: string, line = 1) {
    if (!files.some((f) => f.relative_path === path)) {
      fail("This file is unavailable in the indexed snapshot.");
      return;
    }
    jump({ path, line });
    go(1);
  }
  const ready = status === "completed";
  return (
    <div className="app">
      <aside>
        <h2>
          <Aperture size={29} />
          RepoLens
        </h2>
        <small>WORKSPACE</small>
        <select
          aria-label="Active repository"
          value={id}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">Choose repository</option>
          {repos.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name} · {r.id.slice(0, 5)}
            </option>
          ))}
        </select>
        <button
          className="new"
          onClick={() => {
            add(true);
            fail("");
          }}
        >
          <Plus />
          Import repository
        </button>
        <small>ANALYSIS</small>
        {tabs.map((t, i) => {
          const Icon = icons[i];
          return (
            <button
              key={t}
              disabled={!ready}
              className={tab === i ? "active" : ""}
              onClick={() => {
                go(i);
                add(false);
                fail("");
              }}
            >
              <Icon />
              {t}
            </button>
          );
        })}
        <footer>RepoLens / Local workspace</footer>
      </aside>
      <main>
        <header>
          <FolderGit2 />
          {repo?.name || "Workspace"}
          <ChevronRight />
          {adding ? "Import" : tabs[tab]}
          <span>{status || "Local"}</span>
        </header>
        <article key={id}>
          {error && <div className="warning">{error}</div>}
          {adding || !id ? (
            <div className="intro">
              <small>REPOSITORY ANALYSIS</small>
              <h1>Explore a codebase</h1>
              <p>
                Import a local project folder or a public GitHub repository.
                Source analysis and answers run locally.
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  submit();
                }}
              >
                <label>Repository URL or absolute folder path</label>
                <input
                  value={source}
                  onChange={(e) => input(e.target.value)}
                  placeholder="https://github.com/owner/project"
                  required
                />
                <button className="primary" disabled={pending}>
                  {pending ? "Submitting…" : "Analyze repository"}{" "}
                  <ArrowUpRight />
                </button>
              </form>
            </div>
          ) : !ready ? (
            <section>
              <h1>{repo?.name}</h1>
              <p>
                {status === "rebuild_required"
                  ? "Reanalysis required"
                  : status === "cloning"
                    ? "Retrieving Git history…"
                    : status === "downloading_sources"
                      ? "Downloading source and documentation…"
                      : (status || "Loading") + (status === "error" ? "" : "…")}
              </p>
              {["error", "rebuild_required"].includes(status) && (
                <button onClick={() => submit(true)} disabled={pending}>
                  {status === "rebuild_required"
                    ? "Reanalyze repository"
                    : "Retry analysis"}
                </button>
              )}
            </section>
          ) : (
            <>
              <small>
                {repo?.name} / {id.slice(0, 8)}
              </small>
              <h1>{tabs[tab]}</h1>
              {stats?.warnings?.map((w, i) => (
                <div className="warning" key={i}>
                  {w}
                </div>
              ))}
              {tab === 0 && (
                <>
                  <p>{repo?.url || repo?.local_path}</p>
                  <div className="metrics">
                    {Object.entries({
                      "Indexed files": stats?.supported_files,
                      Symbols: stats?.total_entities,
                      Relationships: stats?.total_relationships,
                      Commits: stats?.commits,
                    }).map(([k, v]) => (
                      <section key={k}>
                        <small>{k}</small>
                        <strong>{v ?? "—"}</strong>
                      </section>
                    ))}
                  </div>
                  <section>
                    <h3>Language distribution</h3>
                    {Object.entries(stats?.languages || {}).map(([lang, n]) => (
                      <div className="bar" key={lang}>
                        {lang}
                        <progress max={files.length || 1} value={n} />
                        {n}
                      </div>
                    ))}
                  </section>
                  <div className="row">
                    <button className="primary" onClick={() => go(2)}>
                      Ask a question <ArrowUpRight />
                    </button>
                    <button disabled={pending} onClick={() => submit(true)}>
                      Reanalyze
                    </button>
                  </div>
                </>
              )}
              {tab === 1 && (
                <Explorer
                  {...{ id, files, focus, open, fail }}
                  graph={(uid) => {
                    setCenter(uid);
                    go(3);
                  }}
                />
              )}
              {[2, 4].includes(tab) && (
                <Ask key={tab} {...{ id, open }} debug={tab === 4} />
              )}
              {tab === 3 && (
                <Diagram {...{ id, center, setCenter, open, fail }} />
              )}
              {tab === 5 && <History {...{ id, open, fail }} />}
            </>
          )}
        </article>
      </main>
    </div>
  );
}

type Open = (path: string, line?: number) => void;
type Context = { id: string; open: Open; fail: (e: string) => void };
function Tree({
  files,
  current,
  open,
  expanded,
  prefix = "",
}: {
  files: FileInfo[];
  current?: string;
  open: Open;
  expanded: boolean;
  prefix?: string;
}) {
  const groups = new Map<string, FileInfo[]>(),
    children: FileInfo[] = [];
  for (const file of files) {
    const path = file.relative_path.slice(prefix.length);
    if (path.includes("/")) {
      const name = path.split("/")[0];
      if (!groups.has(name)) groups.set(name, []);
      groups.get(name)!.push(file);
    } else children.push(file);
  }
  return (
    <>
      {[...groups].map(([name, items]) => (
        <details
          key={name}
          open={
            expanded ||
            items.some((item) => item.id === current) ||
            prefix === ""
          }
        >
          <summary>{name}/</summary>
          <Tree
            files={items}
            current={current}
            expanded={expanded}
            prefix={prefix + name + "/"}
            open={open}
          />
        </details>
      ))}
      {children.map((f) => (
        <button
          aria-label={f.relative_path}
          title={f.relative_path}
          key={f.id}
          className={current === f.id ? "active" : ""}
          onClick={() => open(f.relative_path)}
        >
          <FileCode2 />
          {f.relative_path.slice(prefix.length)}
        </button>
      ))}
    </>
  );
}

function Explorer({
  id,
  files,
  focus,
  open,
  fail,
  graph,
}: Context & {
  files: FileInfo[];
  focus: { path: string; line: number };
  graph: (uid: string) => void;
}) {
  const [filter, search] = useState(""),
    [code, set] = useState(""),
    [symbols, fill] = useState<SymbolInfo[]>([]);
  const file = files.find((f) => f.relative_path === focus.path) || files[0];
  useEffect(() => {
    if (!file) return;
    let active = true;
    set("");
    fill([]);
    Promise.all([
      api<{ content: string }>("/repositories/" + id + "/files/" + file.id),
      api<SymbolInfo[]>("/entities/" + id + "?limit=500&file_id=" + file.id),
    ])
      .then(([r, s]) => {
        if (active) {
          set(r.content);
          fill(s);
        }
      })
      .catch((e) => fail(String(e)));
    return () => {
      active = false;
    };
  }, [file?.id]);
  useEffect(() => {
    document.querySelector(".highlight")?.scrollIntoView({ block: "center" });
  }, [code, focus]);
  return (
    <div className="explore">
      <section>
        <input
          placeholder="Filter paths"
          value={filter}
          onChange={(e) => search(e.target.value)}
        />
        <Tree
          files={files.filter((f) =>
            f.relative_path.toLowerCase().includes(filter.toLowerCase()),
          )}
          current={file?.id}
          open={open}
          expanded={!!filter}
        />
      </section>
      <section>
        <h3>{file?.relative_path}</h3>
        <div className="row">
          {symbols.map((s) => (
            <button key={s.id} onClick={() => open(s.file_path, s.start_line)}>
              {s.name}
            </button>
          ))}
        </div>
        {file && (
          <button onClick={() => graph(file.id)}>
            Explore connections <Network />
          </button>
        )}
        {symbols
          .filter(
            (s) =>
              s.start_line === focus.line &&
              ["function", "class", "method", "interface"].includes(s.type),
          )
          .map((s) => (
            <button key={s.id} onClick={() => graph(s.id)}>
              Dependencies of {s.name}
              <Network />
            </button>
          ))}
        <pre>
          {code.split("\n").map((line, i) => (
            <div key={i} className={focus.line === i + 1 ? "highlight" : ""}>
              <b>{i + 1}</b>
              {line}
            </div>
          ))}
        </pre>
      </section>
    </div>
  );
}
function Ask({ id, debug, open }: Omit<Context, "fail"> & { debug: boolean }) {
  const [question, set] = useState(""),
    [result, show] = useState<Result>(),
    [waiting, busy] = useState(false),
    [error, fail] = useState("");
  const [history, list] = useState<{ question: string; answer: string }[]>([]);
  useEffect(() => {
    if (!debug)
      api<typeof history>("/repositories/" + id + "/queries")
        .then(list)
        .catch((e) => fail(String(e)));
  }, [id, result]);
  async function send() {
    busy(true);
    show(undefined);
    fail("");
    try {
      show(
        await api<Result>("/query/" + id + (debug ? "/localize" : ""), {
          question,
        }),
      );
    } catch (e) {
      fail(String(e));
    } finally {
      busy(false);
    }
  }
  return (
    <>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <label>
          {debug
            ? "Error message or stack trace"
            : "Question about this snapshot"}
        </label>
        <textarea
          value={question}
          minLength={3}
          maxLength={6000}
          required
          onChange={(e) => set(e.target.value)}
          placeholder={
            debug
              ? 'File "src/app.py", line 42…'
              : "Where is authentication implemented?"
          }
        />
        <button className="primary" disabled={waiting}>
          <Search />
          {waiting
            ? "Working locally…"
            : debug
              ? "Find likely locations"
              : "Ask RepoLens"}
        </button>
      </form>
      {error && <div className="warning">{error}</div>}
      {result && (
        <>
          <section>
            <div className="answer">
              {debug ? result.explanation : result.answer}
            </div>
            {!debug && (
              <small>
                Retrieval {result.retrieval_metadata.retrieval_time_ms} ms ·
                Generation {result.retrieval_metadata.generation_time_ms} ms
              </small>
            )}
          </section>
          {result.warning && <div className="warning">{result.warning}</div>}
          {debug && !result.candidates.length && (
            <p>
              No matching symbols. Include the relative file path and line
              number, for example Backend/main.py:69.
            </p>
          )}
          <h3>{debug ? "Ranked candidates" : "Retrieved evidence"}</h3>
          {debug
            ? result.candidates.map((e, i) => (
                <section key={e.id}>
                  <small>
                    #{i + 1} · {e.reason}
                  </small>
                  <button onClick={() => open(e.file_path, e.line)}>
                    {e.name} · {e.file_path}:{e.line}
                    <ArrowUpRight />
                  </button>
                  {e.source_line && <pre>{e.source_line}</pre>}
                  {e.history_warning && <p>{e.history_warning}</p>}
                  {e.line_commit && (
                    <p>
                      Line last changed in {e.line_commit.slice(0, 9)}{" "}
                      {e.line_author && " · " + e.line_author}
                    </p>
                  )}
                  {e.changes.map((c) => (
                    <p key={c.revision}>
                      {c.revision.slice(0, 8)} · {c.author} · {c.subject}
                    </p>
                  ))}
                </section>
              ))
            : result.relevant_entities.map((e, i) => (
                <details key={e.id}>
                  <summary>
                    [E{i + 1}] {e.name} · {e.file_path}:{e.start_line}–
                    {e.end_line}
                  </summary>
                  <pre>{e.code_snippet}</pre>
                  <button onClick={() => open(e.file_path, e.start_line)}>
                    Open source <ArrowUpRight />
                  </button>
                </details>
              ))}
          <h3>Related symbols</h3>
          {result.relationships.slice(0, 30).map((l, i) => (
            <p key={i}>
              {l.source_path} / {l.source_name} → {l.relationship} →{" "}
              {l.target_path} / {l.target_name}{" "}
              {l.confidence < 1 ? "(inferred)" : ""}
            </p>
          ))}
        </>
      )}
      {!debug && history.length > 0 && (
        <>
          <h3>Recent questions</h3>
          {history.map((r, i) => (
            <details key={i}>
              <summary>{r.question}</summary>
              <div className="answer">{r.answer}</div>
            </details>
          ))}
        </>
      )}
    </>
  );
}

function History({ id, open, fail }: Context) {
  const [rows, set] = useState<Change[]>([]),
    [filter, search] = useState(""),
    [offset, page] = useState(0),
    [more, next] = useState(false),
    [loading, load] = useState(true);
  useEffect(() => {
    let active = true;
    load(true);
    api<Change[]>("/repositories/" + id + "/changes?offset=" + offset)
      .then((changes) => {
        if (!active) return;
        set((old) => (offset ? [...old, ...changes] : changes));
        next(changes.length === 100);
      })
      .catch((e) => {
        if (active) fail(String(e));
      })
      .finally(() => {
        if (active) load(false);
      });
    return () => {
      active = false;
    };
  }, [id, offset]);
  const commits = new Map<string, Change[]>();
  for (const c of rows) {
    if (
      ![c.subject, c.author, c.revision, c.path]
        .join(" ")
        .toLowerCase()
        .includes(filter.toLowerCase())
    )
      continue;
    if (!commits.has(c.revision)) commits.set(c.revision, []);
    commits.get(c.revision)!.push(c);
  }
  return (
    <>
      <p>
        {commits.size} matching commits · {rows.length} file changes loaded.
        Select a path to view the indexed snapshot.
      </p>
      <input
        placeholder="Filter paths, authors or commits"
        value={filter}
        onChange={(e) => search(e.target.value)}
      />
      {!loading && !rows.length && (
        <p>
          No commits indexed. Import the Git working tree root containing .git
          or a GitHub URL. Check Overview for analysis warnings.
        </p>
      )}
      {!!rows.length && !commits.size && <p>No matching loaded commits.</p>}
      {[...commits].map(([rev, changes]) => (
        <section key={rev}>
          <small>
            {rev.slice(0, 9)} · {changes[0].date.slice(0, 10)} ·{" "}
            {changes[0].author}
          </small>
          <h3>{changes[0].subject}</h3>
          <div className="row">
            {changes.map((c) => (
              <button key={c.path} onClick={() => open(c.path)}>
                {c.path}
                <ArrowUpRight />
              </button>
            ))}
          </div>
        </section>
      ))}
      {loading ? (
        <p>Loading changes…</p>
      ) : (
        more && (
          <button onClick={() => page(offset + 100)}>Load more changes</button>
        )
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
