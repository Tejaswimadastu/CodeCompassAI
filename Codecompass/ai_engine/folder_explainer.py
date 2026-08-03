from sqlalchemy.orm import Session
from app.models.models import Repository, RepositoryFile, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

FOLDER_EXPLAIN_PROMPT = """You are CodeCompass AI, a senior software architect.
Your task is to analyze the folder structure and symbol metadata below and write a concise, professional explanation of what this folder does in the codebase.

Target Folder Path: {folder_path}

Codebase Metadata:
- Repository Name: {repo_name}
- Primary Language: {primary_language}

Files and AST Symbol Declarations inside "{folder_path}":
{symbols_block}

Please write a concise folder explanation in Markdown format covering:
1. **Primary Purpose**: What is the core responsibility of the files in this folder?
2. **Key Modules**: List the files inside it and summarize what each apparently does based on its path and declared symbols.
3. **Role in Codebase**: How does this folder connect with or serve the rest of the application?
"""

def generate_mock_folder_explanation(folder_path: str, repo: Repository, files_summary: list) -> str:
    """Generates a structured mock folder explanation report for offline runs."""
    normalized_path = folder_path.replace("\\", "/").strip("/")
    
    markdown = f"# Folder Explanation: `{normalized_path}`\n\n"
    markdown += f"*(Offline Mock Module Analysis)*\n\n"
    
    markdown += f"## Module Purpose & Scope\n"
    markdown += f"This folder represents a sub-component of the **{repo.name}** repository (Primary Language: {repo.primary_language or 'Mixed'}).\n"
    markdown += f"It contains **{len(files_summary)}** files on disk.\n\n"
    
    markdown += f"## Contained Modules & Declared Symbols\n"
    for item in files_summary:
        markdown += f"- `{item['path']}`: "
        if item["symbols"]:
            sym_names = [f"`{s['name']}` ({s['type']})" for s in item["symbols"]]
            markdown += f"Declares " + ", ".join(sym_names) + ".\n"
        else:
            markdown += "Contains module logic and helper statements.\n"
            
    markdown += "\n## Codebase Integration\n"
    markdown += f"The modules in `{normalized_path}` handle specialized features in the application context. "
    markdown += "To generate real AI explanations, add your LLM API keys (`GEMINI_API_KEY` or `OPENAI_API_KEY`) to the `.env` settings."
    
    return markdown

def generate_folder_explanation(repo_id: str, folder_path: str, db: Session) -> str:
    """
    Finds all files starting with folder_path, gathers symbols, 
    and requests an LLM explanation with offline mock fallbacks.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    normalized_folder = folder_path.replace("\\", "/").strip("/")
    logger.info(f"Explaining folder '{normalized_folder}' for repository ID: {repo_id}")

    # Query files matching path prefix
    if normalized_folder == "":
        files = db.query(RepositoryFile).filter(RepositoryFile.repository_id == repo.id).all()
    else:
        files = db.query(RepositoryFile).filter(
            RepositoryFile.repository_id == repo.id,
            (RepositoryFile.path.like(f"{normalized_folder}/%")) | (RepositoryFile.path == normalized_folder)
        ).all()
        
    if not files:
        return f"No files found in folder path '{normalized_folder}' inside this repository."

    # Compile symbols for files
    files_summary = []
    symbols_block_lines = []
    
    for f in files:
        chunks = db.query(CodeChunk).filter(
            CodeChunk.file_id == f.id,
            CodeChunk.type.in_(["class", "function"])
        ).all()
        
        symbols = []
        for ch in chunks:
            # Extract first declaration name
            name = "unknown"
            first_line = ch.content.strip().split('\n')[0]
            if first_line.startswith("class "):
                name = first_line.split("class ")[1].split("(")[0].split(":")[0].strip()
            elif first_line.startswith("def "):
                name = first_line.split("def ")[1].split("(")[0].strip()
            elif first_line.startswith("function "):
                name = first_line.split("function ")[1].split("(")[0].strip()
                
            symbols.append({
                "type": ch.type,
                "name": name,
                "start": ch.start_line,
                "end": ch.end_line
            })
            
        files_summary.append({
            "path": f.path,
            "symbols": symbols
        })
        
        # Add formatted prompt string
        symbols_block_lines.append(f"File: {f.path}")
        for sym in symbols:
            symbols_block_lines.append(f"  - [{sym['type'].upper()}] {sym['name']}")
            
    symbols_block = "\n".join(symbols_block_lines)

    # Compile prompt
    prompt = FOLDER_EXPLAIN_PROMPT.format(
        folder_path=normalized_folder or "root",
        repo_name=repo.name,
        primary_language=repo.primary_language or "Mixed",
        symbols_block=symbols_block
    )

    # 3. Call LLM
    logger.info("Executing LLM folder explainer query...")
    explanation = query_llm(prompt)
    
    # 4. Fallback to mock template if API not active
    if not explanation:
        explanation = generate_mock_folder_explanation(normalized_folder or "root", repo, files_summary)
        
    return explanation
