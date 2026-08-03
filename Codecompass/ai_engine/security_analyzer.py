import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

SECURITY_AUDIT_PROMPT = """You are CodeCompass AI, a senior security engineer and penetration tester.
Your task is to analyze the source code below and perform a static security audit, scanning for credentials leaks, hardcoded secrets, SQL injection hazards, command injection paths, and cryptographic flaws.

Source Code Context:
{context_block}

Please generate a detailed Security Report in Markdown format. For each security issue identified, specify:
1. **Severity**: Critical, High, Medium, or Low.
2. **Vulnerability Type**: e.g., Hardcoded Secret, SQL Injection, Command Injection, Weak Cryptography.
3. **Location**: File path and line range.
4. **Description**: Clear explanation of the security hazard and threat model.
5. **Remediation**: Code snippet showing how to secure the code (e.g., using parameterized inputs, config management, etc.).
"""

def scan_offline_security_vulnerabilities(chunks: list) -> list:
    """Performs regex heuristics scanning to flag secrets, SQL injections, and command injection risks offline."""
    vulnerabilities = []
    
    # 1. Command Injection: os.system(f"...") or subprocess.run(..., shell=True) with string formatting
    os_system_injection_re = re.compile(r'os\.system\s*\(\s*f["\']', re.IGNORECASE)
    subproc_injection_re = re.compile(r'subprocess\.(?:run|Popen|call|check_output)\s*\(.*?shell\s*=\s*True', re.IGNORECASE)

    for chunk in chunks:
        filepath = chunk["path"]
        content = chunk["content"]
        start_line = chunk["start_line"]
        
        lines = content.split('\n')
        for idx, line in enumerate(lines):
            line_no = start_line + idx
            line_lower = line.lower()
            
            # Check SQL Injection: has sql terms and string interpolation formatting
            if any(term in line_lower for term in ("select ", "insert ", "update ", "delete ")) and (("f\"" in line_lower or "f'" in line_lower) or (" + " in line_lower or " % " in line_lower or ".format(" in line_lower)):
                vulnerabilities.append({
                    "severity": "Critical",
                    "type": "SQL Injection",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "SQL query is formed using string interpolation (f-string) or string concatenation. This allows attackers to manipulate SQL command syntax and perform database exfiltration/destruction.",
                    "fix": "# Use parameterized SQL syntax\nquery = \"SELECT * FROM users WHERE username = %s\"\ndb.execute(query, (user_input,))"
                })

            # Check Hardcoded Secrets
            if "=" in line:
                parts = line.split("=", 1)
                left = parts[0].strip().lower()
                right = parts[1].strip().replace('\r', '')
                # Check if left operand is a variable matching credentials keywords
                if any(k in left for k in ("key", "secret", "token", "password", "passwd", "credential", "auth")):
                    # Strip outer quotes if present
                    if (right.startswith('"') and right.endswith('"')) or (right.startswith("'") and right.endswith("'")):
                        secret_val = right[1:-1]
                        if len(secret_val) >= 8:
                            # Skip dummy placeholders
                            if not any(placeholder in secret_val.lower() for placeholder in ("your_", "my_", "placeholder", "dummy", "test", "change_me")):
                                vulnerabilities.append({
                                    "severity": "High",
                                    "type": "Hardcoded Secret / Token Leak",
                                    "location": f"`{filepath}` (Line {line_no})",
                                    "description": f"Variable `{left}` is assigned a hardcoded credential value. Hardcoding credentials in source control can expose keys to unauthorized third parties.",
                                    "fix": "# Load credential from secure system environment variable\nimport os\napi_key = os.getenv('API_KEY_ENV')"
                                })

            # Check Command Injection
            if os_system_injection_re.search(line) or subproc_injection_re.search(line):
                vulnerabilities.append({
                    "severity": "High",
                    "type": "Command Injection Risk",
                    "location": f"`{filepath}` (Line {line_no})",
                    "description": "Executing host commands via shell commands using variable interpolation or shell=True settings. Attackers can execute arbitrary command payloads on the underlying operating system.",
                    "fix": "# Use subprocess command arguments list and disable shell context execution\nimport subprocess\nsubprocess.run(['ls', '-la'], shell=False)"
                })
                
    return vulnerabilities

def generate_mock_security_report(vulnerabilities: list) -> str:
    """Formats offline security scanner issues into a structured vulnerability report."""
    markdown = "# Codebase Security Audit Report\n\n"
    markdown += f"*(Offline Mock Security Vulnerability Scan)*\n\n"
    
    if not vulnerabilities:
        markdown += "## Audit Summary\n"
        markdown += "No critical SQL injections, credentials assignments, or shell execution vulnerabilities were flagged in this codebase.\n"
        return markdown
        
    markdown += f"The scanner identified **{len(vulnerabilities)}** security vulnerabilities:\n\n"
    
    for idx, vuln in enumerate(vulnerabilities):
        markdown += f"### Vulnerability {idx + 1}: [{vuln['severity']}] {vuln['type']}\n"
        markdown += f"- **Location**: {vuln['location']}\n"
        markdown += f"- **Threat Vector**: {vuln['description']}\n"
        markdown += f"- **Remediation Guide**:\n"
        markdown += f"```python\n{vuln['fix']}\n```\n\n"
        
    markdown += "---\n"
    markdown += "To trigger real AI-driven logic audit security checks, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def generate_security_report(repo_id: str, db: Session) -> str:
    """
    Retrieves codebase chunks, triggers static vulnerability scans or LLM prompts, and returns a security booklet.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Auditing security for repository ID: {repo_id}")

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
        return "No source code files were found to run the security audit."

    # 1. Run offline static scanning rules
    vulnerabilities = scan_offline_security_vulnerabilities(formatted_chunks)

    # 2. Build prompt for LLM
    context_block = "\n".join(context_lines)
    prompt = SECURITY_AUDIT_PROMPT.format(context_block=context_block)

    # 3. Call LLM
    logger.info("Executing LLM security query...")
    report = query_llm(prompt)
    
    # Fallback to mock report if LLM key is absent
    if not report:
        report = generate_mock_security_report(vulnerabilities)
        
    return report
