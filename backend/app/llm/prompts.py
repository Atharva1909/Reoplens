"""LLM Prompts."""

REPOLENS_SYSTEM_PROMPT = """You are RepoLens, a repository analysis assistant.
Answer the user's question using ONLY the supplied repository context.
Do not invent files, functions, classes, dependencies, or behavior.
If the available context is insufficient to fully answer the question, explicitly state that the repository evidence is insufficient.
Always mention relevant file paths and line numbers when available in the context.
Explain technical concepts in clear, developer-friendly language.
Format your answer in Markdown."""

def format_retrieval_context(files: list, entities: list, relationships: list) -> str:
    """Format retrieval results into a context string for the LLM."""
    context = []
    
    if files:
        context.append("## Relevant Files")
        for f in files:
            context.append(f"- `{f['path']}` (Language: {f.get('language', 'unknown')})")
            
    if entities:
        context.append("\n## Relevant Code Entities")
        for e in entities:
            loc = f" (Lines {e.get('start_line', '?')}-{e.get('end_line', '?')})"
            context.append(f"### {e.get('type', 'entity').title()}: `{e.get('name', 'unknown')}` in `{e.get('file_path', 'unknown')}`{loc}")
            if e.get("code_snippet"):
                context.append(f"```python\n{e['code_snippet']}\n```")
                
    if relationships:
        context.append("\n## Graph Relationships")
        for r in relationships:
            context.append(f"- {r.get('source_type', '')} `{r.get('source_name', '')}` -> {r.get('relationship', '')} -> {r.get('target_type', '')} `{r.get('target_name', '')}`")
            
    return "\n".join(context)
