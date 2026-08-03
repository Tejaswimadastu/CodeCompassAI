import os
from fastapi import (
    APIRouter, 
    Depends, 
    HTTPException, 
    UploadFile, 
    File, 
    Form, 
    status, 
    BackgroundTasks
)
from sqlalchemy.orm import Session
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.models import User, Repository, RepositoryFile, CodeChunk, Embedding
from app.schemas.repository import RepositoryOut, RepositoryImport, RepositorySearch
from app.services.repository import (
    get_uploads_dir, 
    get_repositories_dir, 
    extract_zip, 
    scan_repository_metadata,
    delete_local_repository,
    clone_git_repository
)
from app.utils.logger import logger

router = APIRouter(prefix="/repositories", tags=["Repositories"])

def process_uploaded_zip(repo_id: str, zip_path: str, extract_to: str, db_session_factory):
    """Background task to extract ZIP file, scan codebase files, parse, and build vector indexes."""
    db: Session = db_session_factory()
    try:
        logger.info(f"Background task started: processing repo_id={repo_id}")
        
        # 1. Extract ZIP
        extract_zip(zip_path, extract_to)
        
        # 2. Scan metadata and update main record
        size, file_count, primary_lang = scan_repository_metadata(extract_to)
        logger.info(f"Scan complete: size={size} bytes, files={file_count}, language={primary_lang}")
        
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo:
            repo.size_bytes = size
            repo.file_count = file_count
            repo.primary_language = primary_lang
            db.commit()
            
        # 3. Call full indexer pipeline (commits files, chunks, FAISS embeddings)
        from app.services.indexer import index_repository
        index_repository(repo_id, db)
        
    except Exception as e:
        logger.error(f"Error in background repository processor: {e}")
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo:
            repo.status = "error"
            db.commit()
    finally:
        db.close()

def process_git_import(repo_id: str, clone_url: str, extract_to: str, db_session_factory):
    """Background task to clone a git repository, scan, parse, and build vector indexes."""
    db: Session = db_session_factory()
    try:
        logger.info(f"Background task started: cloning git repo_id={repo_id}")
        
        # 1. Run Clone
        ok = clone_git_repository(clone_url, extract_to)
        if not ok:
            raise Exception("Git clone subprocess failed.")
            
        # 2. Scan metadata and update main record
        size, file_count, primary_lang = scan_repository_metadata(extract_to)
        logger.info(f"Git scan complete: size={size} bytes, files={file_count}, language={primary_lang}")
        
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo:
            repo.size_bytes = size
            repo.file_count = file_count
            repo.primary_language = primary_lang
            db.commit()
            
        # 3. Call full indexer pipeline (commits files, chunks, FAISS embeddings)
        from app.services.indexer import index_repository
        index_repository(repo_id, db)
        
    except Exception as e:
        logger.error(f"Error in background git clone processor: {e}")
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo:
            repo.status = "error"
            db.commit()
    finally:
        db.close()

@router.post("/upload", response_model=RepositoryOut, status_code=status.HTTP_202_ACCEPTED)
def upload_repository(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    name: str = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a ZIP archive of a repository."""
    # Verify file extension is ZIP
    if not file.filename.endswith('.zip'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only ZIP archives (.zip) are supported."
        )

    # Resolve repo name
    repo_name = name or os.path.splitext(file.filename)[0]
    
    # Save base database record
    repo = Repository(
        name=repo_name,
        owner_id=current_user.id,
        local_path="", # Will be set below
        status="uploading",
        size_bytes=0,
        file_count=0
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)

    # Establish upload and extraction paths
    uploads_dir = get_uploads_dir()
    repos_dir = get_repositories_dir()
    
    zip_path = os.path.join(uploads_dir, f"{repo.id}.zip")
    extract_to = os.path.join(repos_dir, repo.id)
    
    # Update local paths
    repo.local_path = extract_to
    db.commit()
    db.refresh(repo)

    # Write file to disk
    try:
        with open(zip_path, "wb") as buffer:
            shutil_copy = True
            # Read in chunks to manage memory
            while chunk := file.file.read(1024 * 1024):
                buffer.write(chunk)
    except Exception as e:
        repo.status = "error"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to write file to disk: {e}"
        )

    # Define a clean database session factory for background execution
    from app.database.session import SessionLocal
    
    # Queue background task for zip extraction and filesystem parsing
    background_tasks.add_task(
        process_uploaded_zip, 
        repo.id, 
        zip_path, 
        extract_to, 
        SessionLocal
    )

    return repo

@router.post("/import", response_model=RepositoryOut, status_code=status.HTTP_202_ACCEPTED)
def import_repository(
    background_tasks: BackgroundTasks,
    import_in: RepositoryImport,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Import a repository by cloning it from a remote GitHub URL."""
    raw_url = import_in.clone_url.strip()
    if raw_url.endswith('.git'):
        url_for_name = raw_url[:-4]
    else:
        url_for_name = raw_url
        
    extracted_name = url_for_name.split('/')[-1]
    repo_name = import_in.name or extracted_name or "imported-repo"

    # Create base database record
    repo = Repository(
        name=repo_name,
        owner_id=current_user.id,
        clone_url=raw_url,
        local_path="", # Set below
        status="cloning",
        size_bytes=0,
        file_count=0
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)

    repos_dir = get_repositories_dir()
    extract_to = os.path.join(repos_dir, repo.id)

    # Set local folder path
    repo.local_path = extract_to
    db.commit()
    db.refresh(repo)

    from app.database.session import SessionLocal

    # Queue cloning and parsing background task
    background_tasks.add_task(
        process_git_import,
        repo.id,
        raw_url,
        extract_to,
        SessionLocal
    )

    return repo

@router.get("/", response_model=List[RepositoryOut])
def list_repositories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all repositories owned by the authenticated user."""
    return db.query(Repository).filter(Repository.owner_id == current_user.id).all()

@router.get("/{repo_id}", response_model=RepositoryOut)
def get_repository(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve metadata details for a specific repository."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
    return repo

@router.get("/{repo_id}/tree")
def get_repository_tree(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve the nested folder and file tree structure of a repository."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if not os.path.exists(repo.local_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Local codebase files not found. They may have been deleted."
        )
        
    from parser.loader import traverse_repo
    _, tree = traverse_repo(repo.local_path)
    return tree

@router.get("/{repo_id}/languages")
def get_repository_languages(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve language volume statistics and percentage shares for a codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if not os.path.exists(repo.local_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Local codebase files not found. They may have been deleted."
        )
        
    from parser.loader import detect_repository_languages
    return detect_repository_languages(repo.local_path)

@router.get("/{repo_id}/dependencies")
def get_repository_dependencies(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve file import dependency graph and cycle checks for a codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if not os.path.exists(repo.local_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Local codebase files not found. They may have been deleted."
        )
        
    from parser.dependency_graph.analyzer import analyze_dependencies
    return analyze_dependencies(repo.local_path)

@router.get("/{repo_id}/overview")
def get_repository_overview(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate high-level architecture overview and structural analysis of a codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.overview_generator import generate_repository_overview
    overview_md = generate_repository_overview(repo.id, db)
    return {"overview": overview_md}

@router.get("/{repo_id}/explain-folder")
def explain_repository_folder(
    repo_id: str,
    folder_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate high-level architectural explanation of a specific directory folder in the codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.folder_explainer import generate_folder_explanation
    explanation_md = generate_folder_explanation(repo.id, folder_path, db)
    return {"explanation": explanation_md}

@router.get("/{repo_id}/explain-function")
def explain_repository_function(
    repo_id: str,
    function_name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate documentation explanation of a specific function symbol in the codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.function_explainer import generate_function_explanation
    explanation_md = generate_function_explanation(repo.id, function_name, db)
    return {"explanation": explanation_md}

@router.get("/{repo_id}/explain-class")
def explain_repository_class(
    repo_id: str,
    class_name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate documentation explanation of a specific class symbol in the codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.class_explainer import generate_class_explanation
    explanation_md = generate_class_explanation(repo.id, class_name, db)
    return {"explanation": explanation_md}

@router.get("/{repo_id}/explain-business-logic")
def explain_repository_business_logic(
    repo_id: str,
    process_description: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate high-level architectural explanation of a business process flow in the codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.business_logic_explainer import generate_business_logic_explanation
    explanation_md = generate_business_logic_explanation(repo.id, process_description, db)
    return {"explanation": explanation_md}

@router.get("/{repo_id}/summarize-file")
def summarize_repository_file(
    repo_id: str,
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate documentation summary of a specific file in the codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.file_summarizer import generate_file_summary
    summary_md = generate_file_summary(repo.id, file_path, db)
    return {"summary": summary_md}

@router.get("/{repo_id}/generate-readme")
def generate_repository_readme_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate professional README.md documentation content for a codebase."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.readme_generator import generate_repository_readme
    readme_md = generate_repository_readme(repo.id, db)
    return {"readme": readme_md}

@router.get("/{repo_id}/generate-api-docs")
def generate_repository_api_docs(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate professional REST API documentation content for web codebases."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.api_docs_generator import generate_api_docs
    api_docs_md = generate_api_docs(repo.id, db)
    return {"api_docs": api_docs_md}

@router.get("/{repo_id}/generate-project-docs")
def generate_repository_project_docs_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate comprehensive documentation handbook content compiling all scans and manuals."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.project_docs_generator import generate_project_docs
    project_docs_md = generate_project_docs(repo.id, db)
    return {"project_docs": project_docs_md}

@router.get("/{repo_id}/detect-bugs")
def detect_repository_bugs_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Scan the repository files to identify bugs, logic errors, and anti-patterns."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.bug_detector import generate_bug_report
    bugs_md = generate_bug_report(repo.id, db)
    return {"bugs": bugs_md}

@router.get("/{repo_id}/code-quality")
def check_repository_quality_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Scan the repository files to assess code readability, nesting complexity, and structure health."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.code_quality_analyzer import generate_quality_report
    quality_md = generate_quality_report(repo.id, db)
    return {"code_quality": quality_md}

@router.get("/{repo_id}/security-analysis")
def check_repository_security_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Scan the repository files to identify security risks, SQL injections, and exposed secrets."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.security_analyzer import generate_security_report
    security_md = generate_security_report(repo.id, db)
    return {"security_report": security_md}

@router.get("/{repo_id}/detect-missing-exceptions")
def detect_repository_missing_exceptions_api(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Scan the repository files to identify unprotected network, disk I/O, or parsing tasks."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.exception_detector import generate_exceptions_report
    exceptions_md = generate_exceptions_report(repo.id, db)
    return {"missing_exceptions": exceptions_md}

@router.get("/{repo_id}/generate-unit-tests")
def generate_repository_unit_tests_api(
    repo_id: str,
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate unit test code for a target source file in the repository."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from ai_engine.test_generator import generate_unit_tests
    test_code = generate_unit_tests(repo.id, file_path, db)
    return {"test_code": test_code}

@router.post("/{repo_id}/search")
def search_repository(
    repo_id: str,
    search_in: RepositorySearch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Perform vector semantic search over code chunks in a repository."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )
        
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository index is not ready. Current status: {repo.status}"
        )
        
    from vector_store.embedder import query_repository_vector_index
    results = query_repository_vector_index(repo.id, search_in.query, k=search_in.k)
    
    matches = []
    for vector_idx, score in results:
        emb = db.query(Embedding).join(CodeChunk).filter(
            Embedding.vector_id == str(vector_idx),
            CodeChunk.repository_id == repo.id
        ).first()
        
        if emb and emb.chunk:
            chunk = emb.chunk
            matches.append({
                "content": chunk.content,
                "filename": chunk.file.filename if chunk.file else "unknown",
                "path": chunk.file.path if chunk.file else "unknown",
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "type": chunk.type,
                "score": score
            })
            
    return matches

@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repository(
    repo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a repository, its files, and its local index copies."""
    repo = db.query(Repository).filter(
        Repository.id == repo_id, 
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found."
        )

    # 1. Clean up local directories on host machine
    delete_local_repository(repo.id)
    
    # 2. Delete DB record (cascade will clear files, chunks, reports, etc.)
    db.delete(repo)
    db.commit()
    
    return None
