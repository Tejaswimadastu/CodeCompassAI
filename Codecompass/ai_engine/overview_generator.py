from sqlalchemy.orm import Session
from app.models.models import Repository, RepositoryFile, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

OVERVIEW_PROMPT = """You are CodeCompass AI, a senior software architect.
Your task is to analyze the codebase structure metadata below and generate a concise architecture overview of this repository.

Codebase Metadata:
- Repository Name: {repo_name}
- Primary Language: {primary_language}
- File Count: {file_count}
- Total Size: {size_bytes} bytes

Codebase File and Symbol Declarations:
{symbols_block}

Based on this structural metadata, please generate a concise, professional architecture overview in Markdown format. Cover:
1. **High-level Purpose**: Inferred purpose of the codebase.
2. **Key Components**: Identify the core files/modules and their apparent responsibilities.
3. **Architecture & Design**: Summary of design patterns, entrypoints, and library modules.

Keep your response structured, concise, and clean. Do not mention that you did not see the full raw source files. Explain the code structure precisely.
"""

def generate_mock_overview(repo: Repository, files_summary: list) -> str:
    """Generates a structured mock architecture overview for offline runs."""
    markdown = f"# Architecture Overview: {repo.name}\n\n"
    markdown += f"*(Offline Mock Architecture Analysis)*\n\n"
    markdown += f"## Repository Metadata\n"
    markdown += f"- **Language**: {repo.primary_language or 'Unknown'}\n"
    markdown += f"- **File Count**: {repo.file_count} files\n"
    markdown += f"- **Codebase Size**: {repo.size_bytes} bytes\n\n"
    
    markdown += f"## Codebase Components and Structure\n"
    markdown += "Based on the AST symbols, here is a directory map of the codebase modules:\n\n"
    
    for item in files_summary:
        markdown += f"### Module: `{item['path']}`\n"
        if item["symbols"]:
            markdown += "Declares the following structures:\n"
            for symbol in item["symbols"]:
                markdown += f"- **Type**: `{symbol['type']}`, Name: `{symbol['name']}` (Lines {symbol['start']}-{symbol['end']})\n"
        else:
            markdown += "Contains raw module statements and imports.\n"
        markdown += "\n"
        
    markdown += "## Suggested System Integration\n"
    markdown += "To trigger real AI-driven architecture summaries, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    return markdown

def build_symbols_summary(repo_id: str, db: Session) -> list:
    """Queries and formats file lists and symbols into a metadata summary list."""
    files = db.query(RepositoryFile).filter(RepositoryFile.repository_id == repo_id).all()
    summary = []
    
    for f in files:
        # Fetch classes and functions for this file
        chunks = db.query(CodeChunk).filter(
            CodeChunk.file_id == f.id,
            CodeChunk.type.in_(["class", "function"])
        ).all()
        
        symbols = []
        for ch in chunks:
            # Try to extract class/function name from content first line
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
            
        summary.append({
            "path": f.path,
            "symbols": symbols
        })
        
    return summary

def generate_repository_overview(repo_id: str, db: Session) -> str:
    """
    Assembles codebase metadata, builds structural symbol logs,
    and runs architect overview LLM prompts with offline fallbacks.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Generating repository architecture overview for '{repo.name}'...")
    
    # 1. Compile symbol definitions
    files_summary = build_symbols_summary(repo.id, db)
    
    # 2. Build metadata prompt blocks
    symbols_block_lines = []
    for item in files_summary:
        symbols_block_lines.append(f"File: {item['path']}")
        if item["symbols"]:
            for sym in item["symbols"]:
                symbols_block_lines.append(f"  - [{sym['type'].upper()}] {sym['name']} (Lines {sym['start']}-{sym['end']})")
        else:
            symbols_block_lines.append("  - (No class or function declarations found)")
            
    symbols_block = "\n".join(symbols_block_lines)
    
    prompt = OVERVIEW_PROMPT.format(
        repo_name=repo.name,
        primary_language=repo.primary_language or "Mixed",
        file_count=repo.file_count,
        size_bytes=repo.size_bytes,
        symbols_block=symbols_block
    )
    
    # 3. Call LLM
    logger.info("Executing LLM architect query...")
    overview = query_llm(prompt)
    
    # 4. Fallback to mock template if API not active
    if not overview:
        overview = generate_mock_overview(repo, files_summary)
        
    return overview
