import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

API_DOCS_PROMPT = """You are CodeCompass AI, a senior backend developer and technical writer.
Your task is to review the code chunks below and generate a structured REST API documentation manual in Markdown format.

Repository Name: {repo_name}
Primary Language: {primary_language}

Source Code Context:
{routes_context}

Please generate a professional API documentation manual. For each route/controller identified:
1. **Endpoint**: `[METHOD] /path/to/route`
2. **Description**: High-level explanation of what this endpoint handles.
3. **Request Parameters**: Path parameters, query parameters, or body parameters.
4. **Expected Response**: Inferred return structure (JSON, status codes, etc.).

Keep the manual organized by feature area or controller group.
"""

def parse_route_details(code: str) -> list:
    """Scans code text to extract API methods and paths (supporting FastAPI, Flask, Express)."""
    endpoints = []
    lines = code.split('\n')
    
    for idx, line in enumerate(lines):
        stripped = line.strip()
        
        # 1. FastAPI / Flask decorators: @router.get("/path"), @app.post("/path")
        decorator_match = re.search(
            r'@(?:\w+\.)?(get|post|put|delete|patch|options|head|route)\s*\(\s*["\'](.*?)["\']', 
            stripped, 
            re.IGNORECASE
        )
        if decorator_match:
            method = decorator_match.group(1).upper()
            path = decorator_match.group(2)
            
            # Look ahead to find function name
            func_name = "inferred_handler"
            for j in range(idx + 1, min(len(lines), idx + 5)):
                func_match = re.search(r'def\s+(\w+)\s*\(', lines[j])
                if func_match:
                    func_name = func_match.group(1)
                    break
                    
            endpoints.append({
                "method": method,
                "path": path,
                "handler": func_name
            })
            continue

        # 2. NodeJS / Express: router.get("/path", ...), app.post("/path", ...)
        express_match = re.search(
            r'(?:app|router|route)\.(get|post|put|delete|patch)\s*\(\s*["\'](.*?)["\']', 
            stripped, 
            re.IGNORECASE
        )
        if express_match:
            method = express_match.group(1).upper()
            path = express_match.group(2)
            endpoints.append({
                "method": method,
                "path": path,
                "handler": "express_controller"
            })
            
    return endpoints

def generate_mock_api_docs(repo: Repository, endpoints: list) -> str:
    """Generates a structured mock API documentation sheet for offline runs."""
    markdown = f"# API Documentation: `{repo.name}`\n\n"
    markdown += f"*(Offline Mock API Analysis)*\n\n"
    markdown += f"The project contains **{len(endpoints)}** identified web routing endpoints.\n\n"
    
    markdown += "## REST API Reference Table\n\n"
    markdown += "| Method | Endpoint Path | Inferred Handler | Description |\n"
    markdown += "| :--- | :--- | :--- | :--- |\n"
    
    for ep in endpoints:
        desc = f"Executes `{ep['handler']}` business logic."
        markdown += f"| **{ep['method']}** | `{ep['path']}` | `{ep['handler']}` | {desc} |\n"
        
    markdown += "\n## System Integration & Headers\n"
    markdown += "- **Content-Type**: `application/json`\n"
    markdown += "- **Auth Schema**: Bearer token headers (where applicable)\n\n"
    markdown += "To generate real AI-driven endpoint summaries and parameter descriptions, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def generate_api_docs(repo_id: str, db: Session) -> str:
    """
    Scans all repository chunks, extracts routing details,
    and runs LLM API manual generators with offline mock fallbacks.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Generating REST API docs for repository ID: {repo_id}")

    # Query all chunks for this repository
    chunks = db.query(CodeChunk).filter(CodeChunk.repository_id == repo.id).all()
    
    # 1. Parse route definitions
    all_endpoints = []
    routes_context_lines = []
    for ch in chunks:
        endpoints = parse_route_details(ch.content)
        if endpoints:
            all_endpoints.extend(endpoints)
            # Add snippet to LLM prompt
            routes_context_lines.append(f"Source Line Range {ch.start_line}-{ch.end_line}:")
            routes_context_lines.append(ch.content)
            routes_context_lines.append("-" * 30)

    if not all_endpoints:
        return "No API routes or controller definitions were identified in the codebase structure."

    routes_context = "\n".join(routes_context_lines)

    # 2. Format Prompt
    prompt = API_DOCS_PROMPT.format(
        repo_name=repo.name,
        primary_language=repo.primary_language or "Mixed",
        routes_context=routes_context
    )

    # 3. Call LLM
    logger.info("Executing LLM API docs generator query...")
    docs = query_llm(prompt)
    
    # Fallback to mock
    if not docs:
        docs = generate_mock_api_docs(repo, all_endpoints)
        
    return docs
