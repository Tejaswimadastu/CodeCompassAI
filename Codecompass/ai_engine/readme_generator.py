import json
from sqlalchemy.orm import Session
from app.models.models import Repository, RepositoryFile, CodeChunk
from ai_engine.rag_engine import query_llm
from app.utils.logger import logger

README_PROMPT = """You are CodeCompass AI, a senior technical writer and developer advocate.
Your task is to write a comprehensive, professional, and standard README.md markdown file content for the repository "{repo_name}".

Codebase Metadata:
- Repository Name: {repo_name}
- Primary Language: {primary_language}
- File Count: {file_count}

Codebase Structures & Declared Files:
{files_block}

Detected Project Dependencies:
{dependencies_block}

Please generate a professional README.md in Markdown format. The README must include:
1. **Title & Description**: Professional project title and inferred high-level description.
2. **Key Features**: List of functional features inferred from the files list and declared symbol names.
3. **Project Structure**: A brief textual map of the directories and key files.
4. **Prerequisites & Setup**: Local installation, environment settings, and run commands (tailor this to {primary_language} best practices!).
5. **Usage Guide**: Quick examples showing how to interact with the core entry points.

Make it look like a repository README. Do not mention that you generated it based on metadata. Write complete, clean markdown.
"""

def generate_mock_readme(repo: Repository, files: list, dependencies: str) -> str:
    """Generates a structured mock README manual for offline runs."""
    lang = (repo.primary_language or "python").lower()
    
    markdown = f"# {repo.name}\n\n"
    markdown += f"*(Generated Codebase Documentation Manual)*\n\n"
    
    markdown += f"## Description\n"
    markdown += f"This repository contains a **{repo.primary_language or 'Mixed'}** project named `{repo.name}`. "
    markdown += f"It consists of {repo.file_count} source files.\n\n"
    
    markdown += f"## Key Features\n"
    markdown += "- Structural modular components.\n"
    markdown += "- Codebase utilities.\n"
    markdown += "- Configured development environment setup.\n\n"
    
    markdown += f"## Project Directory Map\n"
    for f in files[:10]: # List top 10 files
        markdown += f"- `{f.path}`\n"
    if len(files) > 10:
        markdown += "- ... [Remaining files omitted] ...\n"
    markdown += "\n"
    
    markdown += f"## Prerequisites & Local Installation\n"
    if lang == "python":
        markdown += "Make sure you have Python 3.10+ installed.\n\n"
        markdown += "```bash\n"
        markdown += "# 1. Create a virtual environment\n"
        markdown += "python -m venv .venv\n"
        markdown += "source .venv/bin/activate  # On Windows: .venv\\Scripts\\activate\n\n"
        markdown += "# 2. Install dependencies\n"
        if dependencies != "None detected.":
            markdown += "pip install -r requirements.txt\n"
        else:
            markdown += "pip install -r requirements.txt  # If requirements.txt is present\n"
        markdown += "```\n"
    elif lang in ("javascript", "typescript"):
        markdown += "Make sure you have Node.js 18+ installed.\n\n"
        markdown += "```bash\n"
        markdown += "# Install packages\n"
        markdown += "npm install\n"
        markdown += "```\n"
    else:
        markdown += "Install the required packages based on the codebase language dependencies.\n\n"
        
    if dependencies != "None detected.":
        markdown += "\n### Detected Dependencies Manifest\n"
        markdown += "```text\n"
        markdown += dependencies[:500] # Limit size of manifest print
        if len(dependencies) > 500:
            markdown += "\n... [Truncated] ..."
        markdown += "\n```\n"
        
    markdown += "\n## System Integration\n"
    markdown += "To generate real AI-driven README manuals, configure your `GEMINI_API_KEY` or `OPENAI_API_KEY` in the `.env` settings."
    
    return markdown

def detect_dependencies_manifest(repo_id: str, db: Session) -> str:
    """Checks for requirements.txt or package.json files to extract dependencies list."""
    manifest = db.query(RepositoryFile).filter(
        RepositoryFile.repository_id == repo_id,
        RepositoryFile.filename.in_(["requirements.txt", "package.json"])
    ).first()
    
    if not manifest:
        return "None detected."
        
    if manifest.filename == "requirements.txt":
        return manifest.content
        
    if manifest.filename == "package.json":
        try:
            data = json.loads(manifest.content)
            deps = data.get("dependencies", {})
            dev_deps = data.get("devDependencies", {})
            
            lines = ["NodeJS Dependencies:"]
            for k, v in deps.items():
                lines.append(f"  - {k}: {v}")
            if dev_deps:
                lines.append("Dev Dependencies:")
                for k, v in dev_deps.items():
                    lines.append(f"  - {k}: {v}")
            return "\n".join(lines)
        except Exception:
            return "Failed to parse package.json dependencies."
            
    return "None detected."

def generate_repository_readme(repo_id: str, db: Session) -> str:
    """
    Scans files, matches packages specifications, and executes prompt README generation.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Generating repository README for '{repo.name}'...")

    # 1. Fetch files list
    files = db.query(RepositoryFile).filter(RepositoryFile.repository_id == repo.id).all()
    
    # Compile files list metadata block
    files_lines = []
    for f in files:
        files_lines.append(f"- {f.path} (Size: {f.size_bytes} bytes)")
    files_block = "\n".join(files_lines)
    
    # 2. Extract dependencies
    dependencies = detect_dependencies_manifest(repo.id, db)
    
    # 3. Format Prompt
    prompt = README_PROMPT.format(
        repo_name=repo.name,
        primary_language=repo.primary_language or "Mixed",
        file_count=repo.file_count,
        files_block=files_block,
        dependencies_block=dependencies
    )

    # 4. Call LLM
    logger.info("Executing LLM README generator query...")
    readme = query_llm(prompt)
    
    # Fallback to mock if API key not present
    if not readme:
        readme = generate_mock_readme(repo, files, dependencies)
        
    return readme
