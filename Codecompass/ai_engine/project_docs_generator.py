from sqlalchemy.orm import Session
from app.models.models import Repository
from ai_engine.overview_generator import generate_repository_overview
from ai_engine.readme_generator import generate_repository_readme
from ai_engine.api_docs_generator import generate_api_docs
from parser.loader import traverse_repo, detect_repository_languages
from app.utils.logger import logger

def format_directory_tree_docs(node: dict, indent: int = 0) -> str:
    """Recursively parses standard directory tree node dict into structured markdown text."""
    lines = []
    prefix = "  " * indent
    name = node.get("name", "")
    ntype = node.get("type", "file")
    
    if ntype == "directory":
        lines.append(f"{prefix}- **{name}/**")
        for child in node.get("children", []):
            lines.append(format_directory_tree_docs(child, indent + 1))
    else:
        lines.append(f"{prefix}- {name}")
        
    return "\n".join(lines)

def generate_project_docs(repo_id: str, db: Session) -> str:
    """
    Orchestrates compilation of overview, directories, languages, readme, and API docs.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        return "Repository not found."
        
    logger.info(f"Consolidating full project documentation for '{repo.name}'...")

    # 1. Load language stats
    try:
        lang_stats = detect_repository_languages(repo.local_path)
        lang_block = "### Language Allocation\n"
        for stat in lang_stats:
            lang_block += f"- **{stat['language']}**: {stat['percentage']:.1f}% ({stat['size_bytes']} bytes, {stat['files_count']} files)\n"
    except Exception as e:
        logger.error(f"Failed to fetch language stats for docs: {e}")
        lang_block = "Language statistics calculation failed."

    # 2. Load directory tree structure
    try:
        _, tree = traverse_repo(repo.local_path)
        tree_block = "```text\n" + format_directory_tree_docs(tree) + "\n```"
    except Exception as e:
        logger.error(f"Failed to fetch directory tree for docs: {e}")
        tree_block = "Directory tree crawl failed."

    # 3. Generate architectural overview
    logger.info("Generating architectural overview section...")
    overview = generate_repository_overview(repo.id, db)

    # 4. Generate README manual
    logger.info("Generating README installation section...")
    readme = generate_repository_readme(repo.id, db)

    # 5. Generate API specification manual
    logger.info("Generating API documentation section...")
    api_docs = generate_api_docs(repo.id, db)

    # 6. Assemble Booklet
    logger.info("Assembling booklet chapters...")
    booklet = f"# CodeCompass Project Handbook: `{repo.name}`\n\n"
    booklet += "This document compiles the automated architecture scans, setup guidelines, code distribution, and route specification references for the codebase.\n\n"
    
    booklet += "---\n\n"
    booklet += "## Chapter 1: Architectural Overview\n\n"
    booklet += overview + "\n\n"
    
    booklet += "---\n\n"
    booklet += "## Chapter 2: Directory & Structure Layout\n\n"
    booklet += tree_block + "\n\n"
    
    booklet += "---\n\n"
    booklet += "## Chapter 3: Codebase Language Metrics\n\n"
    booklet += lang_block + "\n\n"
    
    booklet += "---\n\n"
    booklet += "## Chapter 4: Installation & Development Setup\n\n"
    booklet += readme + "\n\n"
    
    booklet += "---\n\n"
    booklet += "## Chapter 5: REST API Reference Manual\n\n"
    booklet += api_docs + "\n\n"
    
    booklet += "*(Handbook Generation Complete)*\n"
    
    return booklet
