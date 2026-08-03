from sqlalchemy.orm import Session
from app.models.models import Repository, RepositoryFile, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

FILE_SUMMARIZE_PROMPT = """You are CodeCompass AI, a senior software engineer.
Your task is to analyze the source code below and write a concise, professional documentation summary of what the file "{file_path}" does.

File Path: {file_path}
Symbols Declared in File:
{symbols_block}

Source Code:
```
{code_content}
```

Please write a concise markdown summary covering:
1. **Core Responsibility**: High-level explanation of the file's primary purpose.
2. **Key Definitions**: A quick summary of the main classes, methods, and functions declared inside.
3. **Dependencies**: Highlight any external frameworks or custom modules imported and utilized.
"""

def generate_mock_file_summary(file_path: str, repo_file: RepositoryFile, symbols: list) -> str:
    """Generates a structured mock file summary report for offline runs."""
    markdown = f"# File Summary: `{file_path}`\n\n"
    markdown += f"*(Offline Mock File Analysis)*\n\n"
    
    markdown += f"## File Metadata\n"
    markdown += f"- **Filename**: `{repo_file.filename}`\n"
    markdown += f"- **Path**: `{repo_file.path}`\n"
    markdown += f"- **Language**: {repo_file.language or 'Unknown'}\n"
    markdown += f"- **File Size**: {repo_file.size_bytes} bytes\n\n"
    
    markdown += f"## Declared Code Components\n"
    if symbols:
        markdown += "This module declares the following AST structures:\n"
        for sym in symbols:
            markdown += f"- **Type**: `{sym['type']}`, Name: `{sym['name']}` (Lines {sym['start']}-{sym['end']})\n"
    else:
        markdown += "This file contains raw module execution blocks and import setups.\n"
        
    markdown += "\n## Source Code Snippet\n"
    # Show first 500 characters of the file
    snippet = repo_file.content[:500]
    if len(repo_file.content) > 500:
        snippet += "\n... [Remaining content truncated] ..."
        
    markdown += f"```python\n{snippet}\n```\n\n"
    markdown += "To generate real AI-driven architecture summaries, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    return markdown

def generate_file_summary(repo_id: str, file_path: str, db: Session) -> str:
    """
    Finds file in repository, gathers symbols, and requests an LLM summary.
    """
    normalized_path = file_path.replace("\\", "/").strip("/")
    logger.info(f"Summarizing file '{normalized_path}' for repository ID: {repo_id}")
    
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    # Query file matching the path
    repo_file = db.query(RepositoryFile).filter(
        RepositoryFile.repository_id == repo_id,
        RepositoryFile.path == normalized_path
    ).first()
    
    if not repo_file:
        return f"File '{normalized_path}' was not found in this repository."

    # Gather symbols
    chunks = db.query(CodeChunk).filter(
        CodeChunk.file_id == repo_file.id,
        CodeChunk.type.in_(["class", "function"])
    ).all()
    
    symbols = []
    symbols_block_lines = []
    for ch in chunks:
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
        
        symbols_block_lines.append(f"- [{ch.type.upper()}] {name} (Lines {ch.start_line}-{ch.end_line})")
        
    symbols_block = "\n".join(symbols_block_lines) if symbols_block_lines else "None declared."

    # Prepare prompt (limit file content if extremely large to prevent context overflow)
    max_chars = 6000
    code_content = repo_file.content
    if len(code_content) > max_chars:
        code_content = code_content[:max_chars] + "\n... [Content truncated due to size limits] ..."

    prompt = FILE_SUMMARIZE_PROMPT.format(
        file_path=normalized_path,
        symbols_block=symbols_block,
        code_content=code_content
    )

    # Call LLM
    logger.info("Executing LLM file summarizer query...")
    summary = query_llm(prompt)
    
    # Fallback if key not set
    if not summary:
        summary = generate_mock_file_summary(normalized_path, repo_file, symbols)
        
    return summary
