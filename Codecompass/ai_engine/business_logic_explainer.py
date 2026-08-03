from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk, Embedding
from vector_store.embedder import query_repository_vector_index
from ai_engine.rag_engine import query_llm, build_context_block
from app.utils.logger import logger

BUSINESS_LOGIC_PROMPT = """You are CodeCompass AI, a senior systems analyst and software architect.
Your task is to analyze the source code context below and write a detailed documentation guide explaining how the business process/workflow "{process_description}" is implemented in this codebase.

Target Workflow: {process_description}

Retrieved Code Context:
{context_block}

Please generate a detailed explanation in Markdown format covering:
1. **Flow Overview**: A high-level description of how this business flow operates in the system.
2. **Step-by-Step Sequence**: Trace the execution sequence through the matched files and functions, calling out specific file paths, class names, methods, and line ranges.
3. **Key Logic & Constraints**: Highlight validation checks, security protocols, or error handling mechanisms in this flow.
"""

def generate_mock_business_explanation(process_description: str, repo: Repository, context_chunks: list) -> str:
    """Generates a structured mock business process flow explanation report for offline runs."""
    files = list({c.get("path", "unknown") for c in context_chunks})
    
    markdown = f"# Business Flow Guide: `{process_description}`\n\n"
    markdown += f"*(Offline Mock Workflow Analysis)*\n\n"
    
    markdown += f"## Workflow Overview\n"
    markdown += f"This report documents how the process *\"{process_description}\"* is orchestrated within the **{repo.name}** repository.\n"
    markdown += f"The flow is localized across **{len(files)}** source files.\n\n"
    
    markdown += f"## Detailed Execution Sequence\n"
    markdown += "Based on AST vector matches, the execution path traverses the following modules:\n\n"
    
    for idx, chunk in enumerate(context_chunks):
        markdown += f"### Step {idx + 1}: Module `{chunk['path']}`\n"
        markdown += f"- **Symbol Type**: `{chunk['type']}`\n"
        markdown += f"- **Code Range**: Lines {chunk['start_line']}-{chunk['end_line']}\n"
        markdown += f"- **Code Segment Snippet**:\n"
        markdown += f"```python\n{chunk['content']}\n```\n\n"
        
    markdown += "## Systems Integration & Setup\n"
    markdown += "To generate real AI-driven execution traces and architectural decisions, add your LLM API keys (`GEMINI_API_KEY` or `OPENAI_API_KEY`) to the `.env` settings."
    
    return markdown

def generate_business_logic_explanation(repo_id: str, process_description: str, db: Session) -> str:
    """
    Queries relevant chunks via vector search and synthesizes a workflow explanation.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Explaining business logic workflow '{process_description}' for repository ID: {repo_id}")

    # 1. Query vector index using the process description as the query
    logger.info(f"Querying vector store for process description: '{process_description}'")
    vector_results = query_repository_vector_index(repo.id, process_description, k=4)
    
    # Resolve vector IDs to chunk dictionaries
    context_chunks = []
    for vector_idx, score in vector_results:
        emb = db.query(Embedding).join(CodeChunk).filter(
            Embedding.vector_id == str(vector_idx),
            CodeChunk.repository_id == repo.id
        ).first()
        
        if emb and emb.chunk:
            chunk = emb.chunk
            context_chunks.append({
                "content": chunk.content,
                "filename": chunk.file.filename if chunk.file else "unknown",
                "path": chunk.file.path if chunk.file else "unknown",
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "type": chunk.type
            })

    if not context_chunks:
        return f"I could not find any relevant code blocks to explain the process '{process_description}'."

    # 2. Build prompt
    context_block = build_context_block(context_chunks)
    prompt = BUSINESS_LOGIC_PROMPT.format(
        process_description=process_description,
        context_block=context_block
    )

    # 3. Call LLM
    logger.info("Executing LLM business logic explainer query...")
    explanation = query_llm(prompt)
    
    # 4. Fallback to mock if API key not present
    if not explanation:
        explanation = generate_mock_business_explanation(process_description, repo, context_chunks)
        
    return explanation
