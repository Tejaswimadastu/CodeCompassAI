import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

BUG_DETECTION_PROMPT = """You are CodeCompass AI, a senior security researcher and principal QA engineer.
Your task is to analyze the source code below and perform a static audit to identify potential bugs, logical errors, security vulnerabilities, or anti-patterns.

Source Code Context:
{context_block}

Please generate a detailed bug report in Markdown format. For each issue identified, specify:
1. **Severity**: High, Medium, or Low.
2. **Location**: File path and line range.
3. **Description**: Clear description of the potential bug and why it is problematic.
4. **Proposed Fix**: Code snippet showing how to resolve the issue safely.
"""

def scan_offline_bugs(chunks: list) -> list:
    """Performs regex-based pattern matching to flag basic logical errors offline."""
    issues = []
    
    # 1. Bare exceptions: except:
    bare_except_re = re.compile(r'except\s*:', re.IGNORECASE)
    
    # 2. Mutable default arguments: def name(val=[]) or def name(val={})
    mutable_default_re = re.compile(r'def\s+\w+\s*\(.*?\w+\s*=\s*(\[\]|\{\})', re.IGNORECASE)
    
    # 3. Dangerous Comparison: == None (should use is None)
    none_comparison_re = re.compile(r'==\s*None\b')

    # 4. Division by zero check: / 0 or /0.0
    div_zero_re = re.compile(r'/\s*0(?:\.0+)?\b')

    for chunk in chunks:
        filepath = chunk["path"]
        content = chunk["content"]
        start_line = chunk["start_line"]
        
        lines = content.split('\n')
        for idx, line in enumerate(lines):
            line_no = start_line + idx
            
            # Check division by zero
            if div_zero_re.search(line):
                issues.append({
                    "severity": "High",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "Division by zero detected. Running this division statement will raise a runtime `ZeroDivisionError`.",
                    "fix": "# Add a check for zero bounds\nif divisor != 0:\n    result = value / divisor"
                })

            # Check bare except
            if bare_except_re.search(line):
                issues.append({
                    "severity": "Medium",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "Bare `except:` statement matched. Catching all exceptions blindly can hide unexpected bugs, KeyboardInterrupts, or system exits.",
                    "fix": "# Catch specific exceptions\ntry:\n    ...\nexcept ValueError as e:\n    logger.error(e)"
                })

            # Check mutable default argument
            if mutable_default_re.search(line):
                issues.append({
                    "severity": "Medium",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "Mutable default argument detected. In Python, default arguments are evaluated once during function definition. Modifying the list/dict will persist modifications across subsequent calls.",
                    "fix": "def handler(value=None):\n    if value is None:\n        value = []"
                })

            # Check None comparison
            if none_comparison_re.search(line):
                issues.append({
                    "severity": "Low",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "Comparing object to `None` using equality operator `==`. PEP 8 recommends using identity check `is None` for comparisons to singletons.",
                    "fix": "if item is None:"
                })
                
    return issues

def generate_mock_bug_report(issues: list) -> str:
    """Formats offline matching patterns issues into a structured bug report."""
    markdown = "# Static Bug Audit Report\n\n"
    markdown += f"*(Offline Mock QA Scanner Results)*\n\n"
    
    if not issues:
        markdown += "## Audit Summary\n"
        markdown += "No critical syntax bugs, division by zero, bare exceptions, or mutable default arguments were flagged in this codebase.\n"
        return markdown
        
    markdown += f"The scanner identified **{len(issues)}** potential anti-patterns and code quality issues.\n\n"
    
    for idx, iss in enumerate(issues):
        markdown += f"### Issue {idx + 1}: [{iss['severity']}] at {iss['location']}\n"
        markdown += f"- **Issue Description**: {iss['description']}\n"
        markdown += f"- **Recommended Remedy**:\n"
        markdown += f"```python\n{iss['fix']}\n```\n\n"
        
    markdown += "---\n"
    markdown += "To trigger real AI-driven logic error detection and security scans, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def generate_bug_report(repo_id: str, db: Session) -> str:
    """
    Retrieves codebase chunks, triggers static scans or LLM prompts, and returns a bug manual.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Scanning bugs for repository ID: {repo_id}")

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
        return "No source code files were found to run the bug audit scanner."

    # 1. Run offline static scanning rules
    offline_issues = scan_offline_bugs(formatted_chunks)

    # 2. Build prompt for LLM
    context_block = "\n".join(context_lines)
    prompt = BUG_DETECTION_PROMPT.format(context_block=context_block)

    # 3. Call LLM
    logger.info("Executing LLM bug scanner query...")
    report = query_llm(prompt)
    
    # Fallback to mock report if LLM key is absent
    if not report:
        report = generate_mock_bug_report(offline_issues)
        
    return report
