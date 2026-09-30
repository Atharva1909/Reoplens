# RepoLens Architecture

## High-Level Architecture Diagram

```mermaid
flowchart TD
    User([Developer])
    
    subgraph Frontend [Frontend (React + Vite)]
        UI[Dashboard & Query UI]
        GraphVis[React Flow Graph Vis]
        CodeVis[Code Explorer]
    end
    
    subgraph Backend [Backend (FastAPI)]
        API[API Router]
        Pipeline[Analysis Orchestrator]
        
        subgraph Analysis Phase
            Scanner[Repository Scanner]
            Parser[Tree-sitter Parsers]
            GraphBuild[NetworkX Graph Builder]
        end
        
        subgraph Retrieval Phase
            HybridSearch[Hybrid Retrieval Engine]
            GraphQuery[k-Hop Context Expansion]
        end
    end
    
    subgraph Storage [Local Storage]
        SQLite[(SQLite DB\nMetadata & Rel)]
        Chroma[(ChromaDB\nVector Index)]
        FS[(Local File System\nCloned Repos)]
    end
    
    subgraph AI [AI Provider]
        Ollama[Local Ollama instance]
        Model((Llama 3.2))
    end
    
    User <--> UI
    UI <--> API
    GraphVis <--> API
    CodeVis <--> API
    
    API --> Pipeline
    Pipeline --> Scanner
    Pipeline --> Parser
    Pipeline --> GraphBuild
    
    Scanner --> FS
    Parser --> FS
    
    GraphBuild --> SQLite
    Pipeline --> Chroma
    
    API --> HybridSearch
    HybridSearch --> SQLite
    HybridSearch --> Chroma
    HybridSearch --> GraphQuery
    
    API --> Ollama
    Ollama --> Model
```

## Data Flow Diagram (DFD Level 0)

The Level 0 DFD illustrates the system from a bird's-eye view.

```mermaid
flowchart LR
    Dev[Developer]
    Git[GitHub / Local FS]
    LLM[AI / Ollama]
    
    System((RepoLens System))
    
    Dev -- 1. Repo URL / Path --> System
    System -- 2. Clone / Read Request --> Git
    Git -- 3. Source Code Files --> System
    
    Dev -- 4. Natural Language Query --> System
    System -- 5. Retrieved Code Context --> LLM
    LLM -- 6. Generated Explanation --> System
    
    System -- 7. UI / AI Insights --> Dev
```

## Data Flow Diagram (DFD Level 1)

The Level 1 DFD breaks down the internal processes of RepoLens.

```mermaid
flowchart TD
    Dev[Developer]
    Git[GitHub/FS]
    LLM[Ollama]
    
    P1((1. Scan Repository))
    P2((2. Parse Code & Extract Entities))
    P3((3. Build Graph & Index))
    P4((4. Hybrid Retrieval))
    P5((5. Generate AI Answer))
    
    D1[(SQLite Metadata)]
    D2[(ChromaDB Vectors)]
    D3[(NetworkX Graph)]
    
    Dev -- "Import Repo" --> P1
    P1 -- "Read files" --> Git
    Git -- "Source code" --> P1
    P1 -- "File list" --> P2
    
    P2 -- "AST Analysis" --> P2
    P2 -- "Entities & Relations" --> P3
    
    P3 -- "Store Relations" --> D1
    P3 -- "Embed Snippets" --> D2
    P3 -- "Construct Edges" --> D3
    
    Dev -- "Ask Question" --> P4
    P4 -- "Keyword/SQL Search" --> D1
    P4 -- "Semantic Search" --> D2
    P4 -- "Neighborhood Expansion" --> D3
    
    P4 -- "Ranked Context" --> P5
    P5 -- "Prompt + Context" --> LLM
    LLM -- "Explanation" --> P5
    P5 -- "Final Result" --> Dev
```
