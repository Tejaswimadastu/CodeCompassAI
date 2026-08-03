import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

QUALITY_AUDIT_PROMPT = """You are CodeCompass AI, a principal software architect and software craftsmanship consultant.
Your task is to analyze the source code below and perform a code quality audit, evaluating readability, maintainability, and naming conventions.

Source Code Context:
{context_block}

Please generate a detailed Code Quality Report in Markdown format. The report must include:
1. **Craftsmanship Grade**: An overall letter grade (A, B, C, D, or F) with a brief justification.
2. **Readability & Style**: Feedback on naming conventions, comment guidelines, and styling consistency.
3. **Complexity & Nesting**: Identify files and functions with high cyclomatic complexity, deep nesting, or long parameter counts.
4. **Refactoring Roadmap**: Specific recommendations (referencing file paths and line ranges) to simplify or modularize the code.
"""

def scan_offline_quality_issues(chunks: list) -> list:
    """Performs static metrics scanning to flag complexity, nesting, and styling guidelines offline."""
    issues = []
    
    # regex to scan function signature arguments
    py_func_re = re.compile(r'def\s+(\w+)\s*\((.*?)\)', re.IGNORECASE)
    js_func_re = re.compile(r'function\s+(\w+)\s*\((.*?)\)', re.IGNORECASE)

    for chunk in chunks:
        filepath = chunk["path"]
        content = chunk["content"]
        start_line = chunk["start_line"]
        
        lines = content.split('\n')
        
        # 1. Check Function Length (> 30 lines)
        if len(lines) > 30 and chunk["type"] == "function":
            issues.append({
                "category": "Maintainability (Long Function)",
                "location": f"`{filepath}` (Lines {start_line}-{start_line + len(lines) - 1})",
                "description": f"The function contains {len(lines)} lines of code. Functions exceeding 30 lines are harder to test and read. Consider extracting sub-procedures into helper utilities.",
                "fix": "Deconstruct the method into smaller, single-responsibility functions."
            })
            
        for idx, line in enumerate(lines):
            line_no = start_line + idx
            
            # 2. Check Deep Nesting (4 or more indentation levels, i.e., 16 spaces or 4 tabs)
            # Match lines starting with 16+ spaces or 4+ tabs, followed by non-spaces
            if line.startswith("                ") or line.startswith("\t\t\t\t"):
                stripped = line.strip()
                if stripped and not stripped.startswith("#") and not stripped.startswith("//"):
                    issues.append({
                        "category": "Complexity (Deep Nesting)",
                        "location": f"`{filepath}` (Line {line_no})",
                        "description": "Deep nesting level matched (4 or more indentation levels). Highly nested control flow increases cognitive load and hides edge-case logical bugs.",
                        "fix": "Flatten the branch conditions using guard clauses or extract nested blocks into standalone helper functions."
                    })
                    
            # 3. Check Long Parameter Lists (5 or more parameters)
            py_match = py_func_re.search(line)
            js_match = js_func_re.search(line)
            match = py_match or js_match
            if match:
                func_name = match.group(1)
                args_str = match.group(2)
                # Split args ignoring type annotations if any
                args = [a.strip() for a in args_str.split(',') if a.strip()]
                if len(args) >= 5:
                    issues.append({
                        "category": "Design (Long Parameter List)",
                        "location": f"`{filepath}` (Line {line_no})",
                        "description": f"Function `{func_name}` accepts {len(args)} parameters. Functions with 5 or more parameters make calls verbose and error-prone.",
                        "fix": f"Group parameters into a configuration model, class object, or dictionary context."
                    })
                    
    return issues

def generate_mock_quality_report(repo: Repository, issues: list) -> str:
    """Formats offline quality metrics into a structured architectural code report."""
    # Deduce letter grade based on issue counts
    high_complexity_count = sum(1 for i in issues if "Complexity" in i["category"])
    
    if len(issues) == 0:
        grade = "A"
        justification = "The codebase is compact, modular, and adheres to nesting constraints."
    elif high_complexity_count >= 3 or len(issues) >= 8:
        grade = "C"
        justification = "Multiple modules exceed target complexity metrics and present deep nesting structures."
    else:
        grade = "B"
        justification = "Good craftsmanship overall. Minor adjustments to nesting structures and argument counts recommended."
        
    markdown = f"# Code Quality Scan Report: `{repo.name}`\n\n"
    markdown += f"*(Offline Mock Architecture Craftsman Review)*\n\n"
    
    markdown += f"## 1. Craftsmanship Health Grade: `{grade}`\n"
    markdown += f"**Justification**: {justification}\n\n"
    
    markdown += f"## 2. Refactoring Opportunities\n"
    if not issues:
        markdown += "No critical cyclomatic complexity warnings, long functions, or deep nesting statements were flagged.\n\n"
    else:
        markdown += f"The scanner identified **{len(issues)}** complexity warnings and style recommendations:\n\n"
        for idx, iss in enumerate(issues):
            markdown += f"### Opportunity {idx + 1}: {iss['category']}\n"
            markdown += f"- **Location**: {iss['location']}\n"
            markdown += f"- **Description**: {iss['description']}\n"
            markdown += f"- **Refactoring Remedy**: {iss['fix']}\n\n"
            
    markdown += "---\n"
    markdown += "To trigger real AI-driven architecture design critiques and PEP 8 styling scans, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def generate_quality_report(repo_id: str, db: Session) -> str:
    """
    Scans files for design quality, runs LLM review prompts, and outputs report.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Analyzing code quality for repository ID: {repo_id}")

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
            "end_line": ch.end_line,
            "type": ch.type
        })
        
        # Format block for LLM prompt context
        context_lines.append(f"[{idx + 1}] File: {filepath} (Lines {ch.start_line}-{ch.end_line}, Type: {ch.type})")
        context_lines.append(ch.content)
        context_lines.append("-" * 30)

    if not formatted_chunks:
        return "No source code files were found to run the code quality review."

    # 1. Run offline static metrics scanning
    offline_issues = scan_offline_quality_issues(formatted_chunks)

    # 2. Build prompt for LLM
    context_block = "\n".join(context_lines)
    prompt = QUALITY_AUDIT_PROMPT.format(context_block=context_block)

    # 3. Call LLM
    logger.info("Executing LLM code quality query...")
    report = query_llm(prompt)
    
    # Fallback to mock report if LLM key is absent
    if not report:
        report = generate_mock_quality_report(repo, offline_issues)
        
    return report
