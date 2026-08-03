import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

FUNCTION_EXPLAIN_PROMPT = """You are CodeCompass AI, a senior software engineer.
Your task is to write a concise, professional documentation explanation of the function "{function_name}" in the file "{file_path}".

Function Name: {function_name}
Declared in File: {file_path} (Lines {start_line}-{end_line})

Source Code:
```
{code_content}
```

Please write a concise explanation in Markdown format covering:
1. **Description**: What does this function do?
2. **Parameters**: Identify and describe each input argument, its type (if specified), and its role.
3. **Return Value**: Describe the return type and what it represents.
4. **Key Logic**: Summary of key steps inside the function body.
"""

def parse_function_signature(code: str) -> dict:
    """Parses a function definition line to extract arguments and return type hints."""
    first_line = code.strip().split('\n')[0]
    
    # Matches: def name(args) -> ret: or function name(args) {
    match = re.search(r'(?:def|function)\s+\w+\s*\((.*?)\)(?:\s*->\s*(.*?))?:?', first_line)
    if not match:
        return {"args": ["Self-inferred arguments"], "return_type": "Inferred return value"}
        
    args_raw = match.group(1).strip()
    return_type = match.group(2).strip() if match.group(2) else "None / implicit"
    
    # Split arguments by comma, ignoring type hint commas
    args = []
    current_arg = []
    paren_depth = 0
    bracket_depth = 0
    
    for char in args_raw:
        if char == ',' and paren_depth == 0 and bracket_depth == 0:
            args.append("".join(current_arg).strip())
            current_arg = []
        else:
            if char == '(': paren_depth += 1
            elif char == ')': paren_depth -= 1
            elif char == '[': bracket_depth += 1
            elif char == ']': bracket_depth -= 1
            current_arg.append(char)
            
    if current_arg:
        args.append("".join(current_arg).strip())
        
    # Clean empty args
    args = [a for a in args if a and a != 'self']
    if not args:
        args = ["None"]
        
    return {"args": args, "return_type": return_type}

def generate_mock_function_explanation(function_name: str, file_path: str, chunk: CodeChunk) -> str:
    """Generates a structured mock function documentation analysis for offline runs."""
    sig = parse_function_signature(chunk.content)
    
    markdown = f"# Function Documentation: `{function_name}`\n\n"
    markdown += f"*(Offline Mock Symbol Analysis)*\n\n"
    
    markdown += f"## Symbol Metadata\n"
    markdown += f"- **Function Name**: `{function_name}`\n"
    markdown += f"- **Source File**: `{file_path}`\n"
    markdown += f"- **Declared Lines**: {chunk.start_line} - {chunk.end_line}\n\n"
    
    markdown += f"## Signature & Arguments\n"
    markdown += f"**Parameters**:\n"
    for idx, arg in enumerate(sig["args"]):
        markdown += f"{idx + 1}. `{arg}`: Inferred input argument\n"
    markdown += f"\n**Return Type Hint**: `{sig['return_type']}`\n\n"
    
    markdown += f"## Inferred Purpose & Logic\n"
    markdown += f"The function `{function_name}` implements component logic inside `{file_path}`. "
    markdown += "Below is the raw source block:\n"
    markdown += f"```python\n{chunk.content}\n```\n\n"
    markdown += "To generate real AI explanations, add your LLM API keys (`GEMINI_API_KEY` or `OPENAI_API_KEY`) to the `.env` settings."
    
    return markdown

def generate_function_explanation(repo_id: str, function_name: str, db: Session) -> str:
    """
    Looks up the function chunk in the database and requests an LLM explanation.
    """
    logger.info(f"Explaining function '{function_name}' for repository ID: {repo_id}")
    
    # Query function chunks matching the name in the repo
    chunks = db.query(CodeChunk).filter(
        CodeChunk.repository_id == repo_id,
        CodeChunk.type == "function",
        CodeChunk.name == function_name
    ).order_by(CodeChunk.start_line.asc()).all()
    
    if not chunks:
        # Fallback to loose name matching if exact match not found
        chunks = db.query(CodeChunk).filter(
            CodeChunk.repository_id == repo_id,
            CodeChunk.type == "function",
            CodeChunk.name.like(f"%{function_name}%")
        ).order_by(CodeChunk.start_line.asc()).all()
        
    if not chunks:
        return f"Function symbol '{function_name}' was not found in this repository."

    # Select primary chunk and concatenate split segments if any
    primary_chunk = chunks[0]
    file_path = primary_chunk.file.path if primary_chunk.file else "unknown"
    code_content = "\n".join([ch.content for ch in chunks])

    # Build prompt
    prompt = FUNCTION_EXPLAIN_PROMPT.format(
        function_name=function_name,
        file_path=file_path,
        start_line=primary_chunk.start_line,
        end_line=primary_chunk.end_line,
        code_content=code_content
    )

    # Call LLM
    logger.info("Executing LLM function explainer query...")
    explanation = query_llm(prompt)
    
    # Fallback to mock if API key not present
    if not explanation:
        explanation = generate_mock_function_explanation(function_name, file_path, primary_chunk)
        
    return explanation
