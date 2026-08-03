import os
from typing import List, Dict, Any, Optional
import tree_sitter_language_pack
from app.utils.logger import logger

# Map file extensions to tree-sitter language identifiers
LANGUAGE_MAP = {
    '.py': 'python',
    '.js': 'javascript',
    '.jsx': 'javascript',
    '.ts': 'typescript',
    '.tsx': 'tsx'
}

def get_node_text(node, source_bytes: bytes) -> str:
    """Extract text snippet from the raw source code bytes corresponding to a node."""
    return source_bytes[node.start_byte:node.end_byte].decode('utf-8', errors='ignore')

def extract_leading_comments(start_line_1: int, source_lines: List[str], lang: str) -> str:
    """
    Crawls upwards in source_lines starting just before start_line_1 (1-indexed).
    Accumulates comment blocks (JSDoc, inline //, or #).
    """
    comments: List[str] = []
    current_idx = start_line_1 - 2 # 0-indexed line right above the node
    
    in_block_comment = False
    
    while current_idx >= 0:
        line = source_lines[current_idx].strip()
        
        # JS/TS Block Comments (end marker)
        if lang in ('javascript', 'typescript', 'tsx') and line.endswith('*/'):
            in_block_comment = True
            # Strip end marker
            stripped = line[:-2].strip()
            if stripped.startswith('/*'):
                # Single-line block comment
                comments.insert(0, stripped[2:].lstrip('*').strip())
                break
            comments.insert(0, stripped.lstrip('*').strip())
            current_idx -= 1
            continue
            
        if in_block_comment:
            if line.startswith('/*'):
                comments.insert(0, line[2:].lstrip('*').strip())
                break
            comments.insert(0, line.lstrip('*').strip())
            current_idx -= 1
            continue
            
        # JS/TS Inline Comments
        if lang in ('javascript', 'typescript', 'tsx') and line.startswith('//'):
            comments.insert(0, line[2:].strip())
            current_idx -= 1
            continue
            
        # Python Comments
        if lang == 'python' and line.startswith('#'):
            comments.insert(0, line[1:].strip())
            current_idx -= 1
            continue
            
        # Stop on any non-comment blank or code line
        if line != "":
            break
            
        current_idx -= 1
        
    return "\n".join(comments).strip()

def extract_python_docstring(body_node, source_bytes: bytes) -> str:
    """Checks if the first statement in a Python block is a string literal (docstring)."""
    if not body_node or body_node.type != "block":
        return ""
    if body_node.child_count > 0:
        first_child = body_node.children[0]
        # Direct string child node
        if first_child.type == "string":
            doc = get_node_text(first_child, source_bytes)
            for quote in ('"""', "'''", '"', "'"):
                if doc.startswith(quote) and doc.endswith(quote):
                    return doc[len(quote):-len(quote)].strip()
            return doc.strip()
        # Expression statement child node containing a string child node
        elif first_child.type == "expression_statement" and first_child.child_count > 0:
            expr = first_child.children[0]
            if expr.type == "string":
                doc = get_node_text(expr, source_bytes)
                for quote in ('"""', "'''", '"', "'"):
                    if doc.startswith(quote) and doc.endswith(quote):
                        return doc[len(quote):-len(quote)].strip()
                return doc.strip()
    return ""

def parse_code_ast(code: str, extension: str) -> List[Dict[str, Any]]:
    """
    Parses source code text to find classes, functions, methods, and imports.
    Returns a list of dicts with: name, type, start_line, end_line, docstring.
    """
    lang_name = LANGUAGE_MAP.get(extension.lower())
    if not lang_name:
        return []

    try:
        parser = tree_sitter_language_pack.get_parser(lang_name)
    except Exception as e:
        logger.error(f"Failed to get tree-sitter parser for {lang_name}: {e}")
        return []

    source_bytes = code.encode('utf-8')
    tree = parser.parse(source_bytes)
    root = tree.root_node
    
    source_lines = code.splitlines()
    results: List[Dict[str, Any]] = []

    def traverse(node):
        node_type = node.type
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        
        # --- Python Definitions ---
        if lang_name == "python":
            if node_type == "class_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = get_node_text(name_node, source_bytes)
                    doc = extract_python_docstring(node.child_by_field_name("body"), source_bytes)
                    if not doc:
                        doc = extract_leading_comments(start_line, source_lines, "python")
                    
                    actual_start = start_line
                    if node.parent and node.parent.type == "decorated_definition":
                        actual_start = node.parent.start_point[0] + 1
                        
                    results.append({
                        "name": name,
                        "type": "class",
                        "start_line": actual_start,
                        "end_line": end_line,
                        "docstring": doc
                    })
            elif node_type == "function_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = get_node_text(name_node, source_bytes)
                    doc = extract_python_docstring(node.child_by_field_name("body"), source_bytes)
                    if not doc:
                        doc = extract_leading_comments(start_line, source_lines, "python")
                        
                    actual_start = start_line
                    if node.parent and node.parent.type == "decorated_definition":
                        actual_start = node.parent.start_point[0] + 1
                        
                    results.append({
                        "name": name,
                        "type": "function",
                        "start_line": actual_start,
                        "end_line": end_line,
                        "docstring": doc
                    })
            elif node_type in ("import_statement", "import_from_statement"):
                name = get_node_text(node, source_bytes).strip()
                results.append({
                    "name": name,
                    "type": "import",
                    "start_line": start_line,
                    "end_line": end_line,
                    "docstring": ""
                })

        # --- JS/TS/TSX Definitions ---
        elif lang_name in ("javascript", "typescript", "tsx"):
            if node_type in ("class_declaration", "class"):
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = get_node_text(name_node, source_bytes)
                    doc = extract_leading_comments(start_line, source_lines, lang_name)
                    results.append({
                        "name": name,
                        "type": "class",
                        "start_line": start_line,
                        "end_line": end_line,
                        "docstring": doc
                    })
            elif node_type in ("function_declaration", "function"):
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = get_node_text(name_node, source_bytes)
                    doc = extract_leading_comments(start_line, source_lines, lang_name)
                    results.append({
                        "name": name,
                        "type": "function",
                        "start_line": start_line,
                        "end_line": end_line,
                        "docstring": doc
                    })
            elif node_type == "method_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = get_node_text(name_node, source_bytes)
                    doc = extract_leading_comments(start_line, source_lines, lang_name)
                    results.append({
                        "name": name,
                        "type": "function",
                        "start_line": start_line,
                        "end_line": end_line,
                        "docstring": doc
                    })
            # Arrow functions declared as constants: e.g. const App = () => {}
            elif node_type in ("lexical_declaration", "variable_declaration"):
                for declarator in node.children:
                    if declarator.type == "variable_declarator":
                        val_node = declarator.child_by_field_name("value")
                        if val_node and val_node.type in ("arrow_function", "function_expression"):
                            name_node = declarator.child_by_field_name("name")
                            if name_node:
                                name = get_node_text(name_node, source_bytes)
                                doc = extract_leading_comments(start_line, source_lines, lang_name)
                                results.append({
                                    "name": name,
                                    "type": "function",
                                    "start_line": start_line,
                                    "end_line": end_line,
                                    "docstring": doc
                                })
            elif node_type == "import_statement":
                name = get_node_text(node, source_bytes).strip()
                results.append({
                    "name": name,
                    "type": "import",
                    "start_line": start_line,
                    "end_line": end_line,
                    "docstring": ""
                })

        # Recurse through children
        for child in node.children:
            traverse(child)

    traverse(root)
    return results
