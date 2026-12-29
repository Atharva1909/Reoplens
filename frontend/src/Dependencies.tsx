import { graphlib, layout as layoutGraph } from "@dagrejs/dagre";
import { useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  Position,
  ReactFlow,
} from "@xyflow/react";
import { ArrowLeft, ArrowUpRight, FileCode2, Braces } from "lucide-react";

type Item = {
  id: string;
  file: string;
  path: string;
  name: string;
  line: number;
  kind: string;
};
type Link = {
  source: string;
  target: string;
  kind: string;
  line: number;
  detail: string;
};
type Data = { nodes: Item[]; links: Link[] };
type Props = {
  id: string;
  center: string;
  setCenter: (id: string) => void;
  open: (path: string, line: number) => void;
  fail: (msg: string) => void;
};
export default function Dependencies(props: Props) {
  const [data, set] = useState<Data>();
  const { id, fail } = props;
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/graph/" + id + "/dependencies", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok)
          throw Error(
            (await response.json()).detail || "Cannot load dependencies",
          );
        set(await response.json());
      })
      .catch((e) => {
        if (!controller.signal.aborted) fail(String(e));
      });
    return () => controller.abort();
  }, [id, fail]);
  return data ? (
    <MapView {...props} data={data} />
  ) : (
    <p>Loading file and function dependencies…</p>
  );
}

function MapView({ data, center, setCenter, open }: Props & { data: Data }) {
  const [filter, search] = useState(""),
    [stack, remember] = useState<string[]>([]),
    [direction, show] = useState("Both"),
    [page, turn] = useState(0);
  const byId = useMemo(() => new Map(data.nodes.map((n) => [n.id, n])), [data]);
  const [files, symbols] = useMemo(
    () => [
      data.nodes.filter((n) => n.kind === "file"),
      data.nodes.filter((n) => n.kind !== "file"),
    ],
    [data],
  );
  const overview = center === "all" || center.startsWith("file:");
  const drill = center.startsWith("file:")
    ? byId.get(center.slice(5))
    : undefined;
  const filesMode = !center || overview || byId.get(center)?.kind === "file";
  const project = (uid: string) => (filesMode ? byId.get(uid)!.file : uid);
  const counts = useMemo(() => {
    const sets = new Map<string, Set<string>>();
    for (const { source, target } of data.links) {
      for (const [a, b] of [
        [source, target],
        [byId.get(source)!.file, byId.get(target)!.file],
      ]) {
        if (a === b) continue;
        for (const [x, y] of [
          [a, b],
          [b, a],
        ]) {
          if (!sets.has(x)) sets.set(x, new Set());
          sets.get(x)!.add(y);
        }
      }
    }
    return (key: string) => sets.get(key)?.size ?? 0;
  }, [data, byId]);
  const sorted = (items: Item[]) =>
    items
      .slice()
      .sort(
        (a, b) => counts(b.id) - counts(a.id) || a.path.localeCompare(b.path),
      );
  const focus = drill ?? byId.get(center) ?? sorted(files)[0];
  const local = sorted(symbols.filter((n) => n.file === focus.file));
  function go(uid: string, back = false) {
    if (!uid) return;
    if (back) remember(stack.slice(0, -1));
    else if (uid !== (center || focus.id))
      remember([...stack, center || focus.id]);
    setCenter(uid);
    turn(0);
    search("");
    show("Both");
  }
  const pool = sorted(filesMode ? files : symbols);
  const matches = pool.filter((n) =>
    (n.path + " " + n.name).toLowerCase().includes(filter.toLowerCase()),
  );
  const groups = new Map<string, Link[]>();
  for (const link of data.links) {
    const a = project(link.source),
      b = project(link.target);
    if (a === b || (a !== focus.id && b !== focus.id)) continue;
    const side = a === focus.id ? "out" : "in";
    if (
      (direction === "Uses" && side === "in") ||
      (direction === "Used by" && side === "out")
    )
      continue;
    const key = side + ":" + (side === "in" ? a : b);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(link);
  }
  const entries = [...groups.entries()].sort(
    (a, b) => b[1].length - a[1].length,
  );
  const visible = entries.slice(page * 6, page * 6 + 6);
  const incoming = visible.filter(([key]) => key.startsWith("in:")).length;
  const rows = [0, 0];
  function node(item: Item, key: string, x: number, y: number) {
    return {
      id: key,
      position: { x, y },
      targetPosition: Position.Left,
      sourcePosition: Position.Right,
      className: "dep-node " + (key === "focus" ? "dep-focus" : ""),
      data: {
        uid: item.id,
        label: (
          <div title={item.path + " · " + item.name}>
            <small>
              {key === "focus"
                ? "Selected"
                : key.startsWith("in:")
                  ? "Used by"
                  : "Uses"}{" "}
              · {item.kind}
            </small>
            <div>{item.name}</div>
            <span>
              {item.kind === "file"
                ? item.path.split("/").slice(0, -1).join("/") || "Project root"
                : item.path + ":" + item.line}
            </span>
          </div>
        ),
      },
    };
  }
  const nodes = [node(focus, "focus", 0, 0)];
  const edges = visible.map(([key, links]) => {
    const left = key.startsWith("in:"),
      side = left ? 0 : 1,
      total = left ? incoming : visible.length - incoming;
    nodes.push(
      node(
        byId.get(key.slice(key.indexOf(":") + 1))!,
        key,
        left ? -360 : 360,
        (rows[side]++ - (total - 1) / 2) * 124 + (left ? -18 : 18),
      ),
    );
    const color = left ? "#7063af" : "#087e73";
    return {
      id: key,
      source: left ? key : "focus",
      target: left ? "focus" : key,
      label: [...new Set(links.map((l) => l.kind))].join(" · "),
      style: { stroke: color, strokeWidth: 2 },
      markerEnd: { type: MarkerType.ArrowClosed, color },
      labelStyle: { fontSize: 12, fill: color },
    };
  });
  return (
    <div className="deps">
      <div className="row">
        <button
          disabled={!stack.length}
          onClick={() => go(stack[stack.length - 1], true)}
        >
          <ArrowLeft />
          Back
        </button>
        <button className={overview ? "active" : ""} onClick={() => go("all")}>
          All files
        </button>
        <button
          className={!overview && filesMode ? "active" : ""}
          onClick={() => go(focus.file)}
        >
          <FileCode2 />
          Files
        </button>
        <button
          className={!filesMode ? "active" : ""}
          disabled={!symbols.length}
          onClick={() => go((local[0] ?? sorted(symbols)[0]).id)}
        >
          <Braces />
          Functions & classes
        </button>
      </div>
      {overview ? (
        <Overview key={center} data={data} file={drill} go={go} open={open} />
      ) : (
        <>
          <div className="dep-tools">
            <input
              aria-label="Search dependencies"
              placeholder={
                filesMode ? "Search file paths" : "Search functions or classes"
              }
              value={filter}
              onChange={(e) => search(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && matches.length) go(matches[0].id);
              }}
            />
            <select
              aria-label="Focus dependency"
              value={filter ? "" : focus.id}
              onChange={(e) => go(e.target.value)}
            >
              {filter && (
                <option value="">{matches.length} matches · select one</option>
              )}
              {matches.map((n) => (
                <option key={n.id} value={n.id}>
                  {filesMode ? n.path : n.name + " · " + n.path + ":" + n.line}{" "}
                  ({counts(n.id)})
                </option>
              ))}
            </select>
            <select
              aria-label="Direction"
              value={direction}
              onChange={(e) => {
                turn(0);
                show(e.target.value);
              }}
            >
              {["Both", "Uses", "Used by"].map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </div>
          <div className="row">
            <b>
              {focus.path}
              {!filesMode && " · " + focus.name}
            </b>
            <button onClick={() => open(focus.path, focus.line)}>
              Open source <ArrowUpRight />
            </button>
            {local.length > 0 && (
              <select
                aria-label="Jump to symbol"
                value=""
                onChange={(e) => go(e.target.value)}
              >
                <option value="">Symbols in this file ({local.length})</option>
                {local.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name} · line {n.line}
                  </option>
                ))}
              </select>
            )}
          </div>
          <p>
            Arrows point from the caller to what it uses. Select a node to
            follow its dependencies.
          </p>
          {entries.length > 6 && (
            <div className="row">
              <button disabled={!page} onClick={() => turn(page - 1)}>
                Previous
              </button>
              {page * 6 + 1}–{page * 6 + visible.length} of {entries.length}
              <button
                disabled={(page + 1) * 6 >= entries.length}
                onClick={() => turn(page + 1)}
              >
                Next
              </button>
            </div>
          )}
          <div className="canvas">
            <ReactFlow
              key={focus.id + direction + page}
              nodes={nodes}
              edges={edges}
              nodesConnectable={false}
              nodesDraggable={false}
              fitView
              fitViewOptions={{ maxZoom: 1, padding: 0.13 }}
              minZoom={0.1}
              onNodeClick={(_, n) => go(n.data.uid)}
            >
              <Controls showInteractive={false} />
              <Background />
            </ReactFlow>
          </div>
          {!entries.length ? (
            <p>
              No direct internal dependencies found for this selection.{" "}
              {filesMode
                ? "Choose a symbol to see calls within the file."
                : "Try a different symbol or direction."}
            </p>
          ) : (
            <h3>Why these connections exist</h3>
          )}
          {visible.map(([key, links]) => {
            const n = byId.get(key.slice(key.indexOf(":") + 1))!;
            return (
              <section key={key}>
                <button onClick={() => go(n.id)}>
                  {key.startsWith("in:") ? "Used by" : "Uses"} · {n.name}{" "}
                  <ArrowUpRight />
                </button>
                {links.map((l, i) => {
                  const a = byId.get(l.source)!,
                    b = byId.get(l.target)!;
                  return (
                    <button
                      className="dep-line"
                      key={i}
                      onClick={() => open(a.path, l.line)}
                    >
                      {a.name} {l.kind} {b.name} · {a.path}:{l.line}
                    </button>
                  );
                })}
              </section>
            );
          })}
        </>
      )}
    </div>
  );
}

// Keep the overview independent of the six-neighbor focused view.
function Overview({
  data,
  file,
  go,
  open,
}: {
  data: Data;
  file?: Item;
  go: (uid: string) => void;
  open: Props["open"];
}) {
  const [highlight, setHighlight] = useState("");
  const [selected, select] = useState("");
  const { nodes, edges, items, groups, index } = useMemo(() => {
    const index = new Map(data.nodes.map((n) => [n.id, n]));
    const items = new Set(
      data.nodes
        .filter((n) =>
          file ? n.file === file.id && n.kind !== "file" : n.kind === "file",
        )
        .map((n) => n.id),
    );
    const groups = new Map<string, Link[]>();
    const layout = new graphlib.Graph().setGraph({
      rankdir: "LR",
      nodesep: 28,
      ranksep: 135,
      marginx: 10,
      marginy: 10,
    });
    const connected = new Set<string>();
    for (const link of data.links) {
      const src = index.get(link.source)!,
        dst = index.get(link.target)!;
      if (file && src.file !== file.id && dst.file !== file.id) continue;
      const a = file ? src.id : src.file,
        b = file ? dst.id : dst.file;
      if (a === b || (file && (src.kind === "file" || dst.kind === "file")))
        continue;
      items.add(a);
      items.add(b);
      const key = a + ":" + b;
      if (!groups.has(key)) {
        groups.set(key, []);
        for (const uid of [a, b]) {
          layout.setNode(uid, { width: 216, height: 88 });
          connected.add(uid);
        }
        layout.setEdge(a, b, {});
      }
      groups.get(key)!.push(link);
    }
    if (connected.size) layoutGraph(layout);
    const startY = (layout.graph().height || 0) + 30;
    const cols = Math.max(2, Math.ceil(Math.sqrt(items.size - connected.size)));
    let idle = 0;
    const nodes = Array.from(items, (uid) => {
      const item = index.get(uid)!;
      const pos = layout.node(uid);
      const position = pos
        ? { x: pos.x - 108, y: pos.y - 44 }
        : {
            x: (idle % cols) * 246,
            y: startY + Math.floor(idle++ / cols) * 116,
          };
      const external = file && item.file !== file.id;
      return {
        id: uid,
        position,
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        className:
          "dep-node " + (!pos ? "dep-idle" : external ? "dep-external" : ""),
        data: {
          label: (
            <div title={item.path + (file ? ":" + item.line : "")}>
              <small>
                {external ? "Other file · " : ""}
                {item.kind}
                {!pos ? " · No links" : ""}
              </small>
              <div>{item.name}</div>
              <span>
                {file
                  ? item.path + ":" + item.line
                  : item.path.split("/").slice(0, -1).join("/") ||
                    "Project root"}
              </span>
            </div>
          ),
        },
      };
    });
    const edges = Array.from(groups, ([id, links]) => {
      const [source, target] = id.split(":");
      const color = "#087e73";
      return {
        id,
        source,
        target,
        label: links.length === 1 ? links[0].kind : links.length + " links",
        style: { stroke: color, strokeWidth: 2 },
        interactionWidth: 24,
        markerEnd: { type: MarkerType.ArrowClosed, color },
      };
    });
    return { nodes, edges, items, groups, index };
  }, [data, file]);
  const near = new Set([highlight]);
  for (const e of edges)
    if (e.source === highlight || e.target === highlight) {
      near.add(e.source);
      near.add(e.target);
    }
  const localCount = nodes.filter(
    (n) => !file || index.get(n.id)?.file === file.id,
  ).length;
  return (
    <>
      <div className="row">
        {file && (
          <>
            <b>{file.path}</b>
            <button onClick={() => go(file.id)}>File connections</button>
            <button onClick={() => open(file.path, 1)}>Open source</button>
          </>
        )}
        <small>
          {file ? localCount + " local symbols" : items.size + " indexed files"}{" "}
          · {edges.length} connections
        </small>
      </div>
      <p>
        {file
          ? "Select a function or class to inspect its callers and dependencies. Purple nodes belong to other files."
          : "Select a file to see its functions and classes. Arrows point to the files it uses."}{" "}
        Select an arrow for source evidence.
      </p>
      <select
        aria-label={file ? "Explore symbol" : "Explore file"}
        value=""
        onChange={(e) => go(file ? e.target.value : "file:" + e.target.value)}
      >
        <option value="">{file ? "Choose a symbol…" : "Choose a file…"}</option>
        {nodes.map((n) => {
          const item = index.get(n.id)!;
          return (
            <option key={n.id} value={n.id}>
              {file
                ? item.name + " · " + item.path + ":" + item.line
                : item.path}
            </option>
          );
        })}
      </select>
      {nodes.length === 0 ? (
        <p>
          No functions or classes were indexed for this file. Use File
          connections to inspect its imports or assets.
        </p>
      ) : (
        <div className="canvas overview">
          <ReactFlow
            nodes={nodes.map((n) => ({
              ...n,
              style: { opacity: highlight && !near.has(n.id) ? 0.26 : 1 },
            }))}
            edges={edges.map((e) => ({
              ...e,
              style: {
                ...e.style,
                opacity:
                  highlight && e.source !== highlight && e.target !== highlight
                    ? 0.12
                    : 1,
                strokeWidth: e.id === selected ? 4 : 2,
              },
            }))}
            nodesConnectable={false}
            nodesDraggable={false}
            fitView
            minZoom={0.001}
            fitViewOptions={{ padding: 0.12, maxZoom: 1 }}
            onNodeMouseEnter={(_, n) => setHighlight(n.id)}
            onNodeMouseLeave={() => setHighlight("")}
            onNodeClick={(_, n) => go(file ? n.id : "file:" + n.id)}
            onEdgeClick={(_, edge) => select(edge.id)}
            onPaneClick={() => select("")}
          >
            <Background />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      )}
      {selected && (
        <section>
          <h3>Connection evidence</h3>
          {groups.get(selected)?.map((l, i) => {
            const src = index.get(l.source)!,
              dst = index.get(l.target)!;
            return (
              <button
                className="dep-line"
                key={i}
                onClick={() => open(src.path, l.line)}
              >
                {src.name} {l.kind} {dst.name} · {src.path}:{l.line}
              </button>
            );
          })}
        </section>
      )}
    </>
  );
}
