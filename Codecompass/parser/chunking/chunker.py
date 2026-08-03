import os
from typing import List, Dict, Any
from parser.tree_sitter.ast_analyzer import parse_code_ast

def split_text_overlapping(text: str, max_chars: int = 800, overlap_chars: int = 150) -> List[str]:
    """Helper method to split a long block of text into overlapping segments."""
    if len(text) <= max_chars:
        return [text]
        
    segments: List[str] = []
    start = 0
    while start < len(text):
        end = start + max_chars
        segments.append(text[start:end])
        start += max_chars - overlap_chars
        
        # Guard to prevent infinite loop on zero/negative increments
        if max_chars - overlap_chars <= 0:
            break
            
    return segments

def chunk_file(content: str, filename: str) -> List[Dict[str, Any]]:
    """
    Chunks source code intelligently using AST definitions (classes, functions, and module blocks).
    Size limits: min 100 characters, max 1000 characters.
    """
    _, ext = os.path.splitext(filename.lower())
    
    # Run AST parsing to get definitions (classes, functions, imports)
    ast_items = parse_code_ast(content, ext)
    
    lines = content.splitlines()
    num_lines = len(lines)
    
    # Boolean mask to track which line numbers (1-indexed) are claimed by AST definition nodes
    line_taken = [False] * (num_lines + 1)
    
    chunks: List[Dict[str, Any]] = []

    # 1. Process Class and Top-level Function definitions first
    # Sort by size (start_line to end_line range) descending to capture outer class blocks first,
    # preventing inner methods from being double-processed as duplicate standalone chunks.
    definition_blocks = [item for item in ast_items if item["type"] in ("class", "function")]
    definition_blocks.sort(key=lambda item: item["end_line"] - item["start_line"], reverse=True)

    for item in definition_blocks:
        start_line = item["start_line"]
        end_line = item["end_line"]
        
        # Ensure indices fit within file bounds
        start_idx = max(1, start_line)
        end_idx = min(num_lines, end_line)
        
        # Check if this range has already been fully claimed by a larger node (like an enclosing class)
        range_claimed = all(line_taken[i] for i in range(start_idx, end_idx + 1))
        if range_claimed:
            continue
            
        # Extract source text for this block
        block_text = "\n".join(lines[start_idx - 1:end_idx])
        char_len = len(block_text)
        
        # Mark lines as taken
        for i in range(start_idx, end_idx + 1):
            line_taken[i] = True
            
        # Skip tiny snippets (< 100 characters)
        if char_len < 100:
            continue
            
        # Handle large definitions (> 1000 characters) by splitting with overlap
        if char_len > 1000:
            segments = split_text_overlapping(block_text, max_chars=800, overlap_chars=150)
            
            # Approximate line mapping for segmented parts
            for idx, seg in enumerate(segments):
                approx_lines = seg.count('\n')
                seg_start = start_line + int(idx * approx_lines * 0.8) # approximate increment
                seg_end = min(end_line, seg_start + approx_lines)
                
                chunks.append({
                    "content": seg,
                    "start_line": seg_start,
                    "end_line": seg_end,
                    "type": item["type"], # class or function
                    "name": item.get("name")
                })
        else:
            chunks.append({
                "content": block_text,
                "start_line": start_line,
                "end_line": end_line,
                "type": item["type"],
                "name": item.get("name")
            })

    # 2. Gather remaining code (module level: imports, globals, standalone statements)
    current_module_block: List[str] = []
    block_start_line = 1
    
    for line_num_1 in range(1, num_lines + 1):
        is_free = not line_taken[line_num_1]
        
        if is_free:
            if not current_module_block:
                block_start_line = line_num_1
            current_module_block.append(lines[line_num_1 - 1])
            
            # Compile block if it reaches buffer limit (~800 characters)
            current_text = "\n".join(current_module_block)
            if len(current_text) >= 800:
                if len(current_text.strip()) >= 100:
                    chunks.append({
                        "content": current_text,
                        "start_line": block_start_line,
                        "end_line": line_num_1,
                        "type": "module"
                    })
                current_module_block = []
        else:
            # If line is taken, commit any pending module block
            if current_module_block:
                current_text = "\n".join(current_module_block)
                if len(current_text.strip()) >= 100 and len(current_text) <= 1000:
                    chunks.append({
                        "content": current_text,
                        "start_line": block_start_line,
                        "end_line": line_num_1 - 1,
                        "type": "module"
                    })
                elif len(current_text.strip()) > 1000:
                    # Split if it exceeds 1000 characters
                    segments = split_text_overlapping(current_text, max_chars=800, overlap_chars=150)
                    for idx, seg in enumerate(segments):
                        approx_lines = seg.count('\n')
                        seg_start = block_start_line + int(idx * approx_lines * 0.8)
                        seg_end = min(line_num_1 - 1, seg_start + approx_lines)
                        chunks.append({
                            "content": seg,
                            "start_line": seg_start,
                            "end_line": seg_end,
                            "type": "module"
                        })
                current_module_block = []

    # Commit any remaining lines at EOF
    if current_module_block:
        current_text = "\n".join(current_module_block)
        if len(current_text.strip()) >= 100:
            if len(current_text) <= 1000:
                chunks.append({
                    "content": current_text,
                    "start_line": block_start_line,
                    "end_line": num_lines,
                    "type": "module"
                })
            else:
                segments = split_text_overlapping(current_text, max_chars=800, overlap_chars=150)
                for idx, seg in enumerate(segments):
                    approx_lines = seg.count('\n')
                    seg_start = block_start_line + int(idx * approx_lines * 0.8)
                    seg_end = min(num_lines, seg_start + approx_lines)
                    chunks.append({
                        "content": seg,
                        "start_line": seg_start,
                        "end_line": seg_end,
                        "type": "module"
                    })

    return chunks
