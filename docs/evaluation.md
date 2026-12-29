# RepoLens evaluation and SRS traceability

Windows development run, 29 December 2026. This is a prototype evaluation. The SRS body in sections 3–6 defines the scope. The unrelated medical items in the contents page should be corrected separately in the original document.

## Retrieval experiment

The bundled sample contains 24 supported files and 147 extracted entities. The eight fixed questions and their expected paths are in backend/tests/test_evaluation.py. Each question has one designated target file. Each run ranked up to ten entities and grouped them by file. Reciprocal rank is 1 divided by the first target rank, with zero for a miss. MRR averages this across the eight questions. Timings exclude generation.

| Method | Target file ranks in test order | Top 1 | Top 5 | MRR | Mean retrieval |
|---|---|---:|---:|---:|---:|
| FTS5 and symbol boost | 1, 1, 3, miss, 1, 2, 1, 2 | 4/8 | 7/8 | 0.667 | 2.4 ms |
| Lexical and Chroma fusion with summaries | 1, 1, 2, 3, 1, 2, 1, 1 | 5/8 | 8/8 | 0.792 | 366.0 ms |
| Fusion with two-hop expansion | 1, 1, 2, 5, 1, 2, 1, 1 | 5/8 | 8/8 | 0.775 | 416.7 ms |

The currency-formatting query moved from rank three to five after expansion. Graph retrieval provided additional relationships, with no Top 5 gain here. The questions include exact identifiers and timings come from one ordered run. Rerun on larger, held-out repositories and randomize method order before drawing general conclusions. The experiment did not compare the old weighted baseline or score generated answers.

## Additional observations

* A separate remote import of Atharva1909/Reoplens processed 101 supported files, 742 entities, 458 symbol edges and one commit. Three predefined questions about cloning, Python parsing and line counting retrieved the designated file first. This test used keyword and relationship retrieval with generation and embeddings disabled.
* The isolated Git fixture checks a line-level association between a function, revision and author. Four explicit file and line examples on the sample resolved to the expected first symbol across Python, JavaScript and TypeScript. These are direct frame checks. They cannot estimate how often the system infers an underlying fault from a vague symptom.
* Chrome exercised the live import, source, graph, trace and Qwen answer workflow. The last sample model call took around 33 seconds. Generation latency depends on hardware, prompt size and model state. The browser assertion checks the expected filename. Correctness of all statements still requires human review.
* The default suite uses temporary databases and substitutes for external model services. It passed 13 checks with two optional tests skipped. The embedding benchmark and remote test were also run separately. There is a non-fatal test-client deprecation warning.

## Requirement coverage

| SRS | Implementation and evidence | Remaining validation |
|---|---|---|
| FR-01–04 | Local and GitHub imports, isolated UUID checkout, status, scanning, file changes and authors. Local and remote tests. | Large histories, offline failures and permission handling. |
| FR-05–07 | Tree-sitter Python, JS/TS, Java, HTML and CSS. Per-analysis IDs, two-pass links and persistent Kùzu graph. Mixed grammar and ambiguous JS target tests. | Dynamic and aliased imports, overloaded methods, complex HTML selectors and large-project edge accuracy. |
| FR-08–09 | MiniLM/Chroma, searchable Markdown, README, RST and text chunks. Live embeddings and document tests. | Longer document benchmarks. |
| FR-10–14 | Query endpoint, FTS, rank fusion, bounded relationship expansion, file and symbol evidence with line ranges. | Relevance at scale and additional dependency-heavy questions. |
| FR-15–18 | Local Qwen 2.5, browser answers, explicit fallback and unknown evidence ID rejection. | FR-17 remains partial. Uncited or inaccurate free-text claims can still occur. |
| FR-19–22 | Error input, frame mapping, ranked symbols, inferred neighbors, changes and matching Git blame. | Independent faulty revisions, symptom-only evaluation and maintainer assessment. |
| FR-23–24 | Expandable React Flow graph, focus, hop depth and source links. | Large graph usability and keyboard accessibility. |

## Roadmap status

Tasks 01–03 cover the environment, isolation and ingestion. Tasks 04–06 cover analysis and graph persistence. Tasks 07–10 cover retrieval, generation, Git and localization. Tasks 11–17 cover HTTP routes and the six UI views. These workflows are implemented at prototype scope. Task 18 has Windows integration coverage. Tasks 19–20 have initial results and traceability. Linux execution, scaling tests, broader localization benchmarks, answer assessment and a final independent sign-off remain open.

## Reproduce checks

From the backend directory with the project environment activated, run these PowerShell commands separately.

```powershell
python -m pytest -q
$env:LIVE_TEST="1"
python -m pytest -q -s tests/test_evaluation.py tests/test_flow.py::test_flow
Remove-Item Env:LIVE_TEST
$env:REPOLENS_REMOTE_TEST="1"
python -m pytest -q -s tests/test_remote.py
Remove-Item Env:REPOLENS_REMOTE_TEST
```

The live tests require local Ollama with qwen2.5:3b and the Chroma embedding model. The remote test downloads the public repository to test storage. From frontend run `npx playwright test` with Chrome installed and ports 5196 and 8196 free. Test runs create temporary directories. Source fixtures are never executed as part of repository analysis.

## Follow-up investigation checks

The updated offline suite passed 15 tests with two opt-in checks skipped. The investigation browser test creates two commits, imports the working tree, reloads the page, follows a graph node to source, checks both commits and verifies a stack frame with line attribution and source highlighting. Run it from frontend with `npx playwright test investigation.spec.ts`.

A separate Chrome check after restarting the compiled application verified 17 nodes and 16 visible links at the default depth, 14 commits and a location in Backend/main.py on AI-Based-Comment-Moderator revision e41383f. This verifies navigation and attribution for a supplied frame. It does not measure causal diagnosis accuracy.
