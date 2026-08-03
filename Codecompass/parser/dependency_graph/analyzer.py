import os
import re
from typing import List, Dict, Set, Any, Tuple, Optional
from parser.loader import traverse_repo
from parser.tree_sitter.ast_analyzer import parse_code_ast
from app.utils.logger import logger

def clean_python_import(import_text: str) -> List[str]:
    """
    Extracts module paths from a Python import statement.
    Example: 
      'from app.core.security import hash_pwd' -> ['app.core.security']
      'import os, sys' -> ['os', 'sys']
    """
    # 1. from x import y
    from_match = re.match(r"^from\s+([\w\.]+)\s+import", import_text)
    if from_match:
        return [from_match.group(1)]
        
    # 2. import x, y, z
    import_match = re.match(r"^import\s+(.*)$", import_text)
    if import_match:
        modules = import_match.group(1).split(",")
        return [m.strip().split(" as ")[0].strip() for m in modules]
        
    return []

def clean_jsts_import(import_text: str) -> Optional[str]:
    """
    Extracts the import path from JS/TS import statements.
    Example:
      "import React from './components/Button';" -> "./components/Button"
      "import './styles.css';" -> "./styles.css"
    """
    # Look for matches inside single or double quotes
    match = re.search(r"from\s+['\"]([^'\"]+)['\"]", import_text)
    if match:
        return match.group(1)
        
    # Standalone import 'xxx'
    standalone_match = re.search(r"import\s+['\"]([^'\"]+)['\"]", import_text)
    if standalone_match:
        return standalone_match.group(1)
        
    return None

def resolve_python_import(current_file: str, module_path: str, all_files: Set[str]) -> Optional[str]:
    """Resolves Python module import strings to local project files if available."""
    # Handle relative imports (e.g. ..utils or .security)
    if module_path.startswith('.'):
        # Count leading dots
        dots_count = len(module_path) - len(module_path.lstrip('.'))
        module_subpath = module_path.lstrip('.')
        
        # Go up directories depending on dots
        dir_parts = os.path.dirname(current_file).replace('\\', '/').split('/')
        if dots_count > 1 and len(dir_parts) >= (dots_count - 1):
            base_dir = "/".join(dir_parts[:-(dots_count - 1)])
        else:
            base_dir = "/".join(dir_parts)
            
        resolved_prefix = os.path.join(base_dir, module_subpath.replace('.', '/')).replace('\\', '/')
    else:
        # Absolute import relative to repository root
        resolved_prefix = module_path.replace('.', '/')

    # Try files
    candidate_py = resolved_prefix + ".py"
    candidate_init = os.path.join(resolved_prefix, "__init__.py").replace('\\', '/')
    
    if candidate_py in all_files:
        return candidate_py
    if candidate_init in all_files:
        return candidate_init
        
    return None

def resolve_jsts_import(current_file: str, import_path: str, all_files: Set[str]) -> Optional[str]:
    """Resolves relative JS/TS/TSX import paths to local project files."""
    if not import_path.startswith('.'):
        # Non-relative module imports (npm packages) are ignored for local graph
        return None

    current_dir = os.path.dirname(current_file)
    combined = os.path.normpath(os.path.join(current_dir, import_path)).replace('\\', '/')
    
    # Try common file extensions and folders index files
    candidates = [
        combined,
        combined + '.ts',
        combined + '.tsx',
        combined + '.js',
        combined + '.jsx',
        os.path.join(combined, 'index.ts').replace('\\', '/'),
        os.path.join(combined, 'index.tsx').replace('\\', '/'),
        os.path.join(combined, 'index.js').replace('\\', '/'),
        os.path.join(combined, 'index.jsx').replace('\\', '/')
    ]
    
    for cand in candidates:
        if cand in all_files:
            return cand
            
    return None

def find_circular_dependencies(adjacency_list: Dict[str, List[str]]) -> List[List[str]]:
    """Detect cycles in the directed dependency graph using Depth-First Search."""
    visited: Dict[str, int] = {} # 0: unvisited, 1: visiting, 2: visited
    cycles: List[List[str]] = []
    
    def dfs(node: str, path: List[str]):
        visited[node] = 1 # Mark as visiting
        path.append(node)
        
        for neighbor in adjacency_list.get(node, []):
            if visited.get(neighbor, 0) == 1:
                # Cycle identified! Extract loop path
                idx = path.index(neighbor)
                cycle_path = path[idx:] + [neighbor]
                cycles.append(cycle_path)
            elif visited.get(neighbor, 0) == 0:
                dfs(neighbor, path)
                
        path.pop()
        visited[node] = 2 # Mark as fully visited
        
    for node in adjacency_list:
        if visited.get(node, 0) == 0:
            dfs(node, [])
            
    return cycles

def analyze_dependencies(repo_path: str) -> Dict[str, Any]:
    """
    Crawls a repository, parses import AST nodes, maps edges, and detects cycles.
    Returns: { "nodes": [{"id": file_path}], "edges": [{"source": src, "target": dest}], "cycles": [[path]] }
    """
    flat_files, _ = traverse_repo(repo_path)
    
    # Map all relative paths
    all_files_set = {f["path"] for f in flat_files}
    
    nodes: List[Dict[str, str]] = [{"id": f} for f in all_files_set]
    edges: List[Dict[str, str]] = []
    
    adjacency_list: Dict[str, List[str]] = {f: [] for f in all_files_set}
    
    for f in flat_files:
        rel_path = f["path"]
        ext = f["extension"].lower()
        content = f["content"]
        
        # Parse imports from AST
        ast_results = parse_code_ast(content, ext)
        imports = [item["name"] for item in ast_results if item["type"] == "import"]
        
        for imp in imports:
            resolved: Optional[str] = None
            
            if ext == ".py":
                modules = clean_python_import(imp)
                for mod in modules:
                    resolved = resolve_python_import(rel_path, mod, all_files_set)
                    if resolved and resolved != rel_path:
                        if resolved not in adjacency_list[rel_path]:
                            adjacency_list[rel_path].append(resolved)
                            edges.append({"source": rel_path, "target": resolved})
            elif ext in (".js", ".jsx", ".ts", ".tsx"):
                path_str = clean_jsts_import(imp)
                if path_str:
                    resolved = resolve_jsts_import(rel_path, path_str, all_files_set)
                    if resolved and resolved != rel_path:
                        if resolved not in adjacency_list[rel_path]:
                            adjacency_list[rel_path].append(resolved)
                            edges.append({"source": rel_path, "target": resolved})

    cycles = find_circular_dependencies(adjacency_list)
    
    return {
        "nodes": nodes,
        "edges": edges,
        "circular_dependencies": cycles
    }
