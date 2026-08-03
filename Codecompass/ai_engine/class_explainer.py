import re
from sqlalchemy.orm import Session
from app.models.models import Repository, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

CLASS_EXPLAIN_PROMPT = """You are CodeCompass AI, a senior software engineer.
Your task is to write a concise, professional documentation explanation of the class "{class_name}" in the file "{file_path}".

Class Name: {class_name}
Declared in File: {file_path} (Lines {start_line}-{end_line})

Source Code:
```
{code_content}
```

Please write a concise explanation in Markdown format covering:
1. **Purpose**: What is the core responsibility of this class?
2. **Inheritance**: What base classes does it inherit from (if any)?
3. **Constructor & Attributes**: Explain the constructor and primary attributes initialized.
4. **Declared Methods**: List and briefly explain the methods declared inside this class and what they do.
"""

def parse_class_declaration(code: str) -> dict:
    """Parses class header statement to extract inheritances and methods list."""
    lines = code.strip().split('\n')
    header = lines[0]
    
    # 1. Match inheritance: class Name(Base1, Base2): or class Name extends Base {
    match = re.search(r'class\s+\w+(?:\s*\((.*?)\)|\s+extends\s+(\w+))?', header)
    inherit = "None"
    if match:
        if match.group(1):
            inherit = match.group(1).strip()
        elif match.group(2):
            inherit = match.group(2).strip()
            
    # 2. Extract declared methods (look for indentations def/function lines)
    methods = []
    for line in lines[1:]:
        stripped = line.strip()
        # Python methods
        py_match = re.match(r'def\s+(\w+)\s*\(', stripped)
        if py_match:
            name = py_match.group(1)
            if name != "__init__":
                methods.append(f"`{name}`")
        # JS/TS methods
        js_match = re.match(r'(?:public|private|async|get|set)?\s*(\w+)\s*\((.*?)\)\s*(?::.*?)?\s*\{', stripped)
        if js_match:
            name = js_match.group(1)
            # Skip constructor keywords
            if name not in ("constructor", "if", "for", "while", "switch", "catch"):
                methods.append(f"`{name}`")
                
    if not methods:
        methods = ["No public methods declared."]
        
    return {"inheritance": inherit, "methods": methods}

def generate_mock_class_explanation(class_name: str, file_path: str, chunk: CodeChunk) -> str:
    """Generates a structured mock class documentation analysis for offline runs."""
    info = parse_class_declaration(chunk.content)
    
    markdown = f"# Class Documentation: `{class_name}`\n\n"
    markdown += f"*(Offline Mock Symbol Analysis)*\n\n"
    
    markdown += f"## Symbol Metadata\n"
    markdown += f"- **Class Name**: `{class_name}`\n"
    markdown += f"- **Source File**: `{file_path}`\n"
    markdown += f"- **Declared Lines**: {chunk.start_line} - {chunk.end_line}\n\n"
    
    markdown += f"## Hierarchy & Inheritance\n"
    markdown += f"- **Base Classes / Extends**: `{info['inheritance']}`\n\n"
    
    markdown += f"## Declared Methods\n"
    markdown += "The class declares the following methods:\n"
    for m in info["methods"]:
        markdown += f"- {m}\n"
    markdown += "\n"
    
    markdown += f"## Raw Source Block\n"
    markdown += f"```python\n{chunk.content}\n```\n\n"
    markdown += "To generate real AI explanations, add your LLM API keys (`GEMINI_API_KEY` or `OPENAI_API_KEY`) to the `.env` settings."
    
    return markdown

def generate_class_explanation(repo_id: str, class_name: str, db: Session) -> str:
    """
    Looks up the class chunk in the database and requests an LLM explanation.
    """
    logger.info(f"Explaining class '{class_name}' for repository ID: {repo_id}")
    
    # Query class chunks matching name in the repo
    chunks = db.query(CodeChunk).filter(
        CodeChunk.repository_id == repo_id,
        CodeChunk.type == "class",
        CodeChunk.name == class_name
    ).order_by(CodeChunk.start_line.asc()).all()
    
    if not chunks:
        # Fallback to loose name matching
        chunks = db.query(CodeChunk).filter(
            CodeChunk.repository_id == repo_id,
            CodeChunk.type == "class",
            CodeChunk.name.like(f"%{class_name}%")
        ).order_by(CodeChunk.start_line.asc()).all()
        
    if not chunks:
        return f"Class symbol '{class_name}' was not found in this repository."

    primary_chunk = chunks[0]
    file_path = primary_chunk.file.path if primary_chunk.file else "unknown"
    code_content = "\n".join([ch.content for ch in chunks])

    # Build prompt
    prompt = CLASS_EXPLAIN_PROMPT.format(
        class_name=class_name,
        file_path=file_path,
        start_line=primary_chunk.start_line,
        end_line=primary_chunk.end_line,
        code_content=code_content
    )

    # Call LLM
    logger.info("Executing LLM class explainer query...")
    explanation = query_llm(prompt)
    
    # Fallback to mock if API key not present
    if not explanation:
        explanation = generate_mock_class_explanation(class_name, file_path, primary_chunk)
        
    return explanation
