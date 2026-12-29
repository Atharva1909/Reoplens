# RepoLens

Local repository exploration, evidence-based Q&A and error localization. RepoLens reads projects as data. You do not need to install or run the application being analyzed.

## Run this checkout

From the Reoplens directory on Windows, with the installed environment and built client, start one process.

```powershell
.\env\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open [RepoLens](http://127.0.0.1:8000) or [API documentation](http://127.0.0.1:8000/docs). Start Ollama locally and check `ollama list` for `qwen2.5:3b`. When the model is unavailable the search results still work. Use Ctrl+C to stop the server.

## Fresh installation

Use Python 3.13, Git, Node.js with npm and Ollama. Run from this repository root. The initial package and model downloads require network access. Chroma downloads its default MiniLM embeddings on first use if absent.

```powershell
python -m venv env
.\env\Scripts\python.exe -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
ollama pull qwen2.5:3b
```

On Linux use `python3.13` and `./env/bin/python` in place of the Windows interpreter. Keep a single Uvicorn worker. Optional settings can be placed in a root .env using .env.example. Run the frontend build again and restart FastAPI after changing the client. For UI development run `npm --prefix frontend run dev` with the API already on port 8000.

## Demonstration

1. Choose **Import repository**. Enter the full path to `examples/sample-repository` or a public GitHub HTTPS URL. Monitor the status in the top bar. Review any warnings on the overview. An unchanged analysis may reopen a prior snapshot. Use **Reanalyze** to force a fresh snapshot, including for projects imported before this version.
2. Open **Source explorer**. Expand directories, filter paths, or select a symbol to jump to a line. The viewer shows the indexed snapshot.
3. In **Ask RepoLens**, try “Where is login_user defined?” Expand the evidence cards and check the source. Evidence IDs identify retrieved snippets. A valid ID cannot establish that every generated claim is true.
4. In **Knowledge graph**, choose **All files** to see every indexed file on one canvas. Select a file for its functions, classes and linked symbols from other files, then select a symbol for direct callers and dependencies. Click an arrow to inspect its source evidence. Back retraces these steps. For a focused view, choose Files or Functions & classes. Search for a path or symbol, then follow a node or filter by Uses and Used by. Only the focused view limits the graph to six direct neighbors per page. Open a connection below the graph to inspect its source. File mode combines cross-file imports, calls and references. Function mode also includes calls within a file.
5. Paste `File "src/auth/service.py", line 15, in login_user` in **Investigate error**. Inspect the highlighted line, dependencies and ranked alternatives. A frame identifies an execution site. It does not by itself establish the root cause.
6. Import an actual Git working tree to use **Git history**. The bundled sample is a subfolder without its own Git history. Review commit details alongside matching frames.

## Recover older analyses

A snapshot marked **Reanalysis required** lacks the graph, source snapshots or Git index expected by this version. Choose **Reanalyze repository**. This creates a separate import from the current local directory or current GitHub revision. The previous record stays in the selector. Git history requires a working tree root with commits. For trace matching, a filename alone is accepted when unique. Use the full relative path to disambiguate duplicate filenames.

## Operating boundaries

For personal use on localhost. There is no user authentication. Keep the API private. The service can read local paths available to its process and stores full supported source snapshots, queries, answers, Git metadata, graph data and embeddings on disk. Use only repositories you may process. Do not commit storage, local credentials or environment files. No automatic retention cleanup is provided.

See [architecture](docs/architecture.md) and [evaluation and SRS coverage](docs/evaluation.md).

### GitHub imports

RepoLens requests a partial clone of the default branch and uses sparse checkout for supported source and documentation. Git history remains available, including the history of changes before the current revision. The history view excludes ignored folders such as virtualenv and node_modules. Large datasets, databases and model weights are outside the supported file list. The checkout is for analysis, not for running the imported project.

Each transfer step has a 600-second limit by default. Set GIT_TIMEOUT_SECONDS in the project .env and restart the server to adjust it. On a failed import, choose **Retry analysis** to create a separate checkout. Git may fetch older file contents on demand for line attribution.
