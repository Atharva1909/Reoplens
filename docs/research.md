# Research Traceability

RepoLens is an independent implementation heavily inspired by recent academic research in AI Software Engineering (AISE), specifically focusing on repository-level understanding and retrieval-augmented generation (RAG) for source code.

## 1. REPOGRAPH Influence

**Reference:** *Siru Ouyang et al., "REPOGRAPH: Enhancing AI Software Engineering with Repository-Level Code Graph" (ICLR 2025).*

REPOGRAPH introduces the concept of a repository-level code graph to improve LLM comprehension of large codebases. 

**How it influenced RepoLens:**
- **Repository-Level Representation:** RepoLens treats the entire repository as a connected ecosystem rather than isolated files, a core thesis of the paper.
- **Code Entities:** Like the paper, RepoLens extracts structural entities (files, classes, functions, variables) rather than relying solely on raw text chunks.
- **Relationship Extraction:** RepoLens actively maps `CONTAINS`, `IMPORTS`, `CALLS`, and `INHERITS` relationships.
- **Graph Construction:** Kùzu persists the graph and SQLite stores a copy of resolved symbol edges for retrieval.
- **Graph-Based Context Retrieval (k-hop):** When a user asks about a specific function, RepoLens uses k-hop ego-graph expansion (up to depth 3 for queries) to retrieve not just the function, but its immediate dependencies and callers, ensuring the LLM has the necessary local context without overwhelming the context window.

*Note: RepoLens is a completely independent, local-first developer tool and is not the official implementation of REPOGRAPH. We do not claim their experimental results.*

## 2. Tree-sitter Influence

Tree-sitter is a parser generator tool and an incremental parsing library. It can build a concrete syntax tree for a source file and efficiently update the syntax tree as the source file is edited.

**How it influenced RepoLens:**
- **Robust Parsing:** Instead of brittle Regular Expressions, RepoLens uses standard `tree-sitter-python`, `tree-sitter-javascript`, and `tree-sitter-typescript` bindings.
- **Cross-Language Consistency:** Tree-sitter provides a unified AST structure, allowing our `BaseParser` class to extract functions, classes, and imports using similar logic across multiple languages.

## 3. Retrieval-Augmented Generation (RAG) & Hybrid Search

**References:** 
- *RepoChat: An LLM-Powered Chatbot for GitHub Repository Question-Answering*
- *Context-Aware Code Review Automation: A Retrieval-Augmented Approach*

**How it influenced RepoLens:**
- **Hybrid Search:** Pure semantic search (embeddings) often struggles with exact variable names, while pure keyword search misses conceptual queries ("where does authentication happen?"). RepoLens implements a Hybrid Retrieval engine combining ChromaDB (semantic vector search), SQLite (lexical/keyword search), and SQLite relationship traversal.
- **Prompt Engineering:** The system prompt explicitly instructs the LLM to ground its answers *only* in the retrieved context and cite specific file paths and line numbers. Check the generated claims against the linked evidence. See [evaluation](evaluation.md) for measured results.
