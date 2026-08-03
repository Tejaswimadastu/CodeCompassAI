import os
import zipfile
import shutil
from typing import Dict, Tuple
from app.utils.logger import logger

# List of folder names we always ignore during traversal
IGNORED_DIRS = {
    '.git', '.github', 'node_modules', 'venv', '.venv', 'env', 
    '__pycache__', 'dist', 'build', '.idea', '.vscode'
}

# Mapping of file extensions to programming languages
EXTENSION_MAP = {
    '.py': 'Python',
    '.js': 'JavaScript',
    '.jsx': 'JavaScript',
    '.ts': 'TypeScript',
    '.tsx': 'TypeScript',
    '.java': 'Java',
    '.cpp': 'C++',
    '.cc': 'C++',
    '.cxx': 'C++',
    '.h': 'C++',
    '.hpp': 'C++',
    '.cs': 'C#',
    '.go': 'Go',
    '.rs': 'Rust',
    '.html': 'HTML',
    '.css': 'CSS',
    '.sh': 'Shell',
    '.rb': 'Ruby',
    '.php': 'PHP'
}

def get_repositories_dir() -> str:
    """Get path to local extracted repositories directory."""
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "repositories"))
    os.makedirs(path, exist_ok=True)
    return path

def get_uploads_dir() -> str:
    """Get path to local raw uploads directory."""
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "uploads"))
    os.makedirs(path, exist_ok=True)
    return path

def extract_zip(zip_path: str, extract_to: str) -> None:
    """Extract a ZIP archive to a destination directory."""
    os.makedirs(extract_to, exist_ok=True)
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    logger.info(f"Extracted {zip_path} to {extract_to}")

def scan_repository_metadata(repo_path: str) -> Tuple[int, int, str]:
    """
    Recursively scans the directory to calculate:
    - Total size in bytes of files
    - Total count of files (skipping ignored folders)
    - Primary programming language (based on extension frequency)
    """
    total_size = 0
    file_count = 0
    language_counts: Dict[str, int] = {}

    for root, dirs, files in os.walk(repo_path):
        # Modify dirs in-place to prevent os.walk from entering ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

        for file in files:
            file_path = os.path.join(root, file)
            try:
                # Add file size
                total_size += os.path.getsize(file_path)
                file_count += 1
                
                # Count extensions
                _, ext = os.path.splitext(file.lower())
                if ext in EXTENSION_MAP:
                    lang = EXTENSION_MAP[ext]
                    language_counts[lang] = language_counts.get(lang, 0) + 1
            except Exception as e:
                logger.warning(f"Error reading metadata for file {file_path}: {e}")

    # Determine primary language
    primary_language = "Unknown"
    if language_counts:
        primary_language = max(language_counts, key=language_counts.get) # type: ignore

    return total_size, file_count, primary_language

import stat

def remove_readonly(func, path, excinfo):
    """OnError handler for shutil.rmtree to clean up Windows read-only file lock issues (e.g. .git folders)."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        logger.warning(f"Could not change permissions for path {path}: {e}")

def delete_local_repository(repo_id: str) -> None:
    """Removes local directory and raw upload file for a repository."""
    uploads_dir = get_uploads_dir()
    repos_dir = get_repositories_dir()

    # Raw zip path
    zip_path = os.path.join(uploads_dir, f"{repo_id}.zip")
    if os.path.exists(zip_path):
        try:
            os.remove(zip_path)
            logger.info(f"Deleted raw zip file: {zip_path}")
        except Exception as e:
            logger.error(f"Failed to delete zip file {zip_path}: {e}")

    # Extracted code path
    code_path = os.path.join(repos_dir, repo_id)
    if os.path.exists(code_path):
        try:
            shutil.rmtree(code_path, onerror=remove_readonly)
            logger.info(f"Deleted extracted codebase folder: {code_path}")
        except Exception as e:
            logger.error(f"Failed to delete directory {code_path}: {e}")

    # FAISS vector index path
    try:
        from vector_store.embedder import delete_repository_vector_index
        delete_repository_vector_index(repo_id)
    except Exception as e:
        logger.error(f"Failed to delete FAISS index for {repo_id}: {e}")

import subprocess

def clone_git_repository(clone_url: str, extract_to: str) -> bool:
    """Clones a public git repository using shallow clone for speed and efficiency."""
    try:
        logger.info(f"Cloning Git repository: {clone_url} -> {extract_to}")
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
        result = subprocess.run(
            ["git", "-c", "credential.helper=", "clone", "--depth", "1", clone_url, extract_to],
            capture_output=True,
            text=True,
            timeout=120,
            env=env
        )
        if result.returncode == 0:
            logger.info(f"Git clone succeeded for URL: {clone_url}")
            return True
        else:
            logger.error(f"Git clone failed with exit code {result.returncode}: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        logger.error(f"Git clone timed out for URL: {clone_url}")
        return False
    except Exception as e:
        logger.error(f"Exception during Git clone: {e}")
        return False
