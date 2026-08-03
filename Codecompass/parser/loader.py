import os
import hashlib
from typing import List, Dict, Any, Tuple
from app.utils.logger import logger

# Directories we always ignore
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

# Binary/asset file extensions we do not parse as text files
IGNORED_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.zip', '.tar', 
    '.gz', '.mp3', '.mp4', '.avi', '.exe', '.dll', '.so', '.dylib', 
    '.class', '.pyc', '.woff', '.woff2', '.eot', '.ttf', '.db', '.sqlite'
}

def is_text_file(filename: str) -> bool:
    """Checks if a file is a source text file based on its extension."""
    _, ext = os.path.splitext(filename.lower())
    return ext not in IGNORED_EXTENSIONS

def calculate_file_hash(content: str) -> str:
    """Compute the SHA-256 hash of a string."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()

def traverse_repo(repo_path: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Traverse a repository folder on disk. Returns:
    1. A flat list of dicts with file metadata and content.
    2. A nested tree representation of the folder structure.
    """
    flat_files: List[Dict[str, Any]] = []
    
    # Normalize paths
    repo_path = os.path.abspath(repo_path)
    repo_name = os.path.basename(repo_path)

    # Initialize the root tree node
    tree_root: Dict[str, Any] = {
        "name": repo_name,
        "type": "directory",
        "path": "",
        "children": []
    }

    # Helper dict to look up tree nodes by their relative path
    nodes_lookup: Dict[str, Dict[str, Any]] = {"": tree_root}

    for root, dirs, files in os.walk(repo_path):
        # Modify dirs in-place to ignore directories
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

        # Calculate relative path of root
        rel_root = os.path.relpath(root, repo_path)
        if rel_root == ".":
            rel_root = ""

        # Make sure parent folder nodes are present in the lookup map
        parent_node = nodes_lookup.get(rel_root)
        if not parent_node:
            continue

        # Add subdirectories to the tree structure
        for d in dirs:
            rel_dir_path = os.path.join(rel_root, d).replace('\\', '/')
            dir_node = {
                "name": d,
                "type": "directory",
                "path": rel_dir_path,
                "children": []
            }
            parent_node["children"].append(dir_node)
            nodes_lookup[rel_dir_path] = dir_node

        # Process individual files
        for f in files:
            file_path = os.path.join(root, f)
            rel_file_path = os.path.join(rel_root, f).replace('\\', '/')
            
            # 1. Add file to the folder tree structure
            file_node = {
                "name": f,
                "type": "file",
                "path": rel_file_path
            }
            parent_node["children"].append(file_node)

            # 2. Extract contents if it is a text/source file
            if is_text_file(f):
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as file_handler:
                        content = file_handler.read()
                    
                    size_bytes = len(content.encode('utf-8'))
                    _, ext = os.path.splitext(f)
                    
                    flat_files.append({
                        "path": rel_file_path,
                        "filename": f,
                        "extension": ext,
                        "size_bytes": size_bytes,
                        "hash": calculate_file_hash(content),
                        "content": content
                    })
                except Exception as e:
                    logger.warning(f"Failed to read file contents for {file_path}: {e}")

    return flat_files, tree_root

def detect_repository_languages(repo_path: str) -> Dict[str, Any]:
    """Calculate file count, total size in bytes, and percentage share per language in a codebase."""
    flat_files, _ = traverse_repo(repo_path)
    
    stats: Dict[str, Dict[str, Any]] = {}
    total_bytes_all = 0
    
    for f in flat_files:
        ext = f["extension"].lower()
        lang = EXTENSION_MAP.get(ext, "Other")
        
        if lang not in stats:
            stats[lang] = {
                "file_count": 0,
                "size_bytes": 0,
                "percentage": 0.0
            }
            
        stats[lang]["file_count"] += 1
        stats[lang]["size_bytes"] += f["size_bytes"]
        total_bytes_all += f["size_bytes"]
        
    # Calculate percentage based on size in bytes
    if total_bytes_all > 0:
        for lang in stats:
            stats[lang]["percentage"] = round((stats[lang]["size_bytes"] / total_bytes_all) * 100, 2)
            
    # Sort statistics by size_bytes descending
    sorted_stats = dict(sorted(stats.items(), key=lambda item: item[1]["size_bytes"], reverse=True))
    return sorted_stats
