# Repository analysis and retrieval

The FastAPI process serves the compiled React client and HTTP API. During development the Vite server proxies /api. The browser sends a repository identifier with each request.

```mermaid
flowchart LR
    UI[React client] --> API[FastAPI]
    API --> Job[Background analysis]
    Job --> Scan[Read bounded source snapshots]
    Scan --> Parse[Tree-sitter and document chunks]
    Parse --> Resolve[Resolve all symbols in a second pass]
    Resolve --> Graph[(Kuzu property graph)]
    Resolve --> SQL[(SQLite and FTS5)]
    Parse --> Vec[(Chroma)]
    Job --> Git[Git history]
    Git --> SQL
    Graph --> View[Neighborhood view]
    View --> UI
    SQL --> Search[Rank fusion and relationship traversal]
    Vec --> Search
    Search --> Model[Local Qwen 2.5]
    Model --> UI
    Search --> Debug[Frame and change investigation]
    Git --> Debug
    Debug --> UI
```

## Storage and consistency

* SQLite stores import state, snapshots, symbols, typed edges, Git file changes and query history. File and entity identifiers are generated per analysis. Old snapshots stay readable when their source changes. The status endpoint reports partial indexing warnings.
* Kùzu is an embedded graph database. Each analysis has a separate graph beside SQLite. Graph edges include containment, definitions, calls, imports, inheritance and selected references. The visual neighborhood is read from Kùzu. Retrieval traverses the same resolved symbol edges stored in SQLite. There is no separate Neo4j process.
* Chroma uses one collection per repository ID. Source and document snippets are indexed alongside file summaries. Summary hits boost up to three symbols per file. Keyword ranking uses FTS5 and falls back to SQL when FTS is unavailable.
* Reuse checks the input location, supported source content and extracted history. Analysis jobs use independent SQLite connections. Processing stages run in process. Restarting the server marks incomplete jobs as interrupted. Force reanalysis after changing model or parser settings.

## Limits

The graph is static. Aliases, overloads, CommonJS, dynamic dispatch and generated code can yield unresolved or inferred edges. A lower confidence value identifies heuristics. The graph omits unresolved targets. The source scanner skips ignored directories, non-regular files, links, binary content and files over the configured limit of 1 MiB by default. Documentation is chunked in 32-line blocks.

History covers up to 300 commits. The UI groups changes by commit and loads 100 file changes at a time. Line attribution is attempted for matched frames when the corresponding Git content agrees with the indexed snapshot. Investigations are deterministic ranked evidence, independent of generation. Graph, vector and SQL writes do not share a distributed transaction. Failed or repeated imports may leave unused artifacts.

## Dependency view

The browser uses GET /api/graph/{repo_id}/dependencies. This projection reads the saved source snapshots and symbol index, resolves Python imports and aliases, calls, base classes and selected dependency injection references, JS/TS relative imports and calls, and HTML stylesheet/script links. It supplements these with high-confidence persisted symbol edges. The Kùzu neighborhood API remains available at /api/graph/{repo_id}. The projection leaves containment out and groups cross-file links for navigation. Arrows go from consumer to dependency. A link opens the referencing line when extracted, otherwise the source declaration. Dynamic dispatch, reflection, framework routing and external packages are outside the reliable scope of this static view. This view does not rewrite the retrieval index.
