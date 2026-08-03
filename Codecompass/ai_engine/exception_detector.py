import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

EXCEPTION_AUDIT_PROMPT = """You are CodeCompass AI, a senior reliability engineer and QA developer.
Your task is to analyze the source code below and perform an exception safety audit. Identify critical statements (e.g. file reading/writing, network calls, JSON deserialization, type casting) that are prone to throwing exceptions but are not wrapped in try-except/try-catch safety blocks.

Source Code Context:
{context_block}

Please generate a detailed Missing Exception Report in Markdown format. For each unprotected operation, specify:
1. **Risk Level**: High, Medium, or Low.
2. **Vulnerable Statement**: The line of code.
3. **Location**: File path and line number.
4. **Expected Exceptions**: Exception types that could be raised (e.g. FileNotFoundError, requests.RequestException, ValueError, etc.).
5. **Remediation**: Code block wrapping the operation in try-except statements with sound logging or fallback handling.
"""

def scan_offline_missing_exceptions(chunks: list) -> list:
    """Uses indentation tracing to flag database, network, and file I/O operations lacking exception wrappers."""
    warnings = []
    
    # Risky pattern regexes
    file_io_re = re.compile(r'\b(open|json\.load|json\.loads)\b\s*\(', re.IGNORECASE)
    network_re = re.compile(r'\b(requests\.(?:get|post|put|delete|patch|request))\b\s*\(', re.IGNORECASE)
    cast_re = re.compile(r'\b(int|float)\b\s*\(', re.IGNORECASE)

    for chunk in chunks:
        filepath = chunk["path"]
        content = chunk["content"]
        start_line = chunk["start_line"]
        
        lines = content.split('\n')
        active_try_indents = []
        
        for idx, line in enumerate(lines):
            line_no = start_line + idx
            stripped = line.strip()
            
            # Skip empty lines and comments
            if not stripped or stripped.startswith("#") or stripped.startswith("//"):
                continue
                
            # Measure indentation
            indent = len(line) - len(line.lstrip())
            
            # Pop try blocks that have closed (their indentation level is >= current line's indentation)
            while active_try_indents and active_try_indents[-1] >= indent:
                active_try_indents.pop()
                
            # Check if this line introduces a try block
            if stripped.startswith("try:") or stripped.startswith("try {"):
                active_try_indents.append(indent)
                continue
                
            # If we are inside at least one active try block, this line is protected
            is_protected = len(active_try_indents) > 0
            
            if not is_protected:
                # 1. File I/O checks
                if file_io_re.search(line):
                    warnings.append({
                        "risk": "High",
                        "statement": stripped,
                        "location": f"`{filepath}` (Line {line_no})",
                        "exception": "FileNotFoundError, PermissionError, or json.JSONDecodeError",
                        "fix": "try:\n    with open(filepath, 'r') as f:\n        data = json.load(f)\nexcept (FileNotFoundError, json.JSONDecodeError) as e:\n    logger.error(f'Failed to parse file: {e}')"
                    })
                    
                # 2. Network/API checks
                elif network_re.search(line):
                    warnings.append({
                        "risk": "High",
                        "statement": stripped,
                        "location": f"`{filepath}` (Line {line_no})",
                        "exception": "requests.RequestException (ConnectionError, Timeout, etc.)",
                        "fix": "try:\n    response = requests.get(url, timeout=10)\n    response.raise_for_status()\nexcept requests.RequestException as e:\n    logger.error(f'Network query failed: {e}')"
                    })
                    
                # 3. Type casting checks
                elif cast_re.search(line):
                    warnings.append({
                        "risk": "Medium",
                        "statement": stripped,
                        "location": f"`{filepath}` (Line {line_no})",
                        "exception": "ValueError (if input cannot be converted to numeric representation)",
                        "fix": "try:\n    value = int(raw_input)\nexcept ValueError:\n    value = 0"
                    })
                    
    return warnings

def generate_mock_exceptions_report(warnings: list) -> str:
    """Formats offline reliability scanner exceptions into a structured markdown report."""
    markdown = "# Codebase Exception Safety Audit Report\n\n"
    markdown += f"*(Offline Mock Exception Safety Review)*\n\n"
    
    if not warnings:
        markdown += "## Audit Summary\n"
        markdown += "No unprotected network transactions, file reads, or numeric typecasts were matched outside try-except boundaries.\n"
        return markdown
        
    markdown += f"The scanner identified **{len(warnings)}** unprotected operations:\n\n"
    
    for idx, warn in enumerate(warnings):
        markdown += f"### Unprotected Operation {idx + 1}: [{warn['risk']}] `{warn['statement']}`\n"
        markdown += f"- **Location**: {warn['location']}\n"
        markdown += f"- **Potential Exception**: `{warn['exception']}`\n"
        markdown += f"- **Remediation Guide**:\n"
        markdown += f"```python\n{warn['fix']}\n```\n\n"
        
    markdown += "---\n"
    markdown += "To trigger real AI-driven exception safety audit scans, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def generate_exceptions_report(repo_id: str, db: Session) -> str:
    """
    Retrieves codebase chunks, triggers static safety checks or LLM prompts, and returns exception report.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Auditing exception safety for repository ID: {repo_id}")

    # Gather chunks
    chunks = db.query(CodeChunk).filter(CodeChunk.repository_id == repo.id).all()
    
    # Format chunks dicts for processing
    formatted_chunks = []
    context_lines = []
    for idx, ch in enumerate(chunks):
        filepath = ch.file.path if ch.file else "unknown"
        formatted_chunks.append({
            "content": ch.content,
            "path": filepath,
            "start_line": ch.start_line,
            "end_line": ch.end_line
        })
        
        # Format block for LLM prompt context
        context_lines.append(f"[{idx + 1}] File: {filepath} (Lines {ch.start_line}-{ch.end_line})")
        context_lines.append(ch.content)
        context_lines.append("-" * 30)

    if not formatted_chunks:
        return "No source code files were found to run the exception safety audit."

    # 1. Run offline static scanning rules
    warnings = scan_offline_missing_exceptions(formatted_chunks)

    # 2. Build prompt for LLM
    context_block = "\n".join(context_lines)
    prompt = EXCEPTION_AUDIT_PROMPT.format(context_block=context_block)

    # 3. Call LLM
    logger.info("Executing LLM exception safety query...")
    report = query_llm(prompt)
    
    # Fallback to mock report if LLM key is absent
    if not report:
        report = generate_mock_exceptions_report(warnings)
        
    return report
