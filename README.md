# RepoLens — An AI-Powered Lens into a Repository

RepoLens is a local-first, developer-oriented AI repository intelligence platform. It analyzes entire software repositories, extracts structure and relationships using AST parsing, builds a repository-level code graph, and uses hybrid retrieval (vector + keyword + graph expansion) to answer natural-language queries about your codebase using a local LLM.

Inspired by [REPOGRAPH (ICLR 2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/4a4a3c197deac042461c677219efd36c-Abstract-Conference.html).

## Features

- **Local-First Architecture:** No OpenAI API keys required. Runs entirely on your machine.
- **AST Parsing:** Uses `tree-sitter` for precise extraction of functions, classes, imports, and variables (Python, JS, TS).
- **Code Graph:** Automatically constructs a Directed Graph of your repository (Contains, Imports, Calls, Inherits).
- **Hybrid Search:** Combines ChromaDB (semantic), SQLite (keyword), and NetworkX (k-hop graph expansion) for retrieval.
- **AI Explanations:** Uses Ollama (e.g., Llama 3.2, Qwen 2.5 Coder) to explain code with exact file and line number citations.
- **Interactive Visualization:** Explore your code graph interactively via React Flow.

## Architecture

See `docs/architecture.md` for a detailed system diagram and Data Flow Diagrams.

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS v4, React Flow
- **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLite (`aiosqlite`)
- **Parsing:** Tree-sitter (`tree-sitter-python`, `tree-sitter-javascript`, `tree-sitter-typescript`)
- **Graph:** NetworkX
- **Vector Store:** ChromaDB (using built-in ONNX `all-MiniLM-L6-v2` - no GPU/API required)
- **LLM:** Ollama (`llama3.2` by default)

## Prerequisites (Windows/Linux/Mac)

1. **Python 3.11+**
2. **Node.js 18+**
3. **Ollama** (Optional, but highly recommended for AI explanations)
   - Download from [ollama.com](https://ollama.com)
   - Run: `ollama run llama3.2`

## Installation & Setup

Clone the repository and set up the backend and frontend.

### 1. Backend Setup

```powershell
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
.\venv\Scripts\activate
# On Linux/Mac:
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment (Optional)
copy ..\.env.example ..\.env
```

### 2. Frontend Setup

```powershell
# Open a new terminal and navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

## Running the Application

You need two terminals running simultaneously.

### Start the Backend
```powershell
cd backend
.\venv\Scripts\activate
python -m uvicorn app.main:app --reload --port 8000
```

### Start the Frontend
```powershell
cd frontend
npm run dev
```

Open your browser to `http://localhost:5173`.

## Demo Mode

To test RepoLens without downloading an external repository, use the included sample repository.

1. Open RepoLens in your browser.
2. Go to **Import Repository** (or the Dashboard).
3. Select **Local Path**.
4. Enter the path to the sample repository (e.g., `C:\Users\...\Reoplens\examples\sample-repository`).
5. Click **Analyze**.

## Testing

To run the automated test suite:

```powershell
cd backend
.\venv\Scripts\activate
python -m pytest tests/ -v
```

## Troubleshooting

- **Ollama connection failed:** Ensure Ollama is running in the background. The default URL is `http://localhost:11434`.
- **Database locked error:** RepoLens uses SQLite in WAL mode. If you see locking errors during heavy analysis, ensure the backend process isn't being forcefully killed during DB writes.
- **Tree-sitter parsing fails:** Ensure you are using Python 3.11, 3.12, or 3.13, which have pre-built wheels for `tree-sitter` packages.

## Research References

See `docs/research.md` for details on how academic research (REPOGRAPH, Context-Aware Code Review) influenced the design of RepoLens.
