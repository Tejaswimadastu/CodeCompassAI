import os
from typing import List, Tuple
from sqlalchemy.orm import Session
from app.models.models import Repository, RepositoryFile, CodeChunk, Embedding
from app.config.config import settings
from parser.loader import traverse_repo, EXTENSION_MAP
from parser.chunking.chunker import chunk_file
from vector_store.embedder import build_repository_vector_index
from app.utils.logger import logger

def index_repository(repo_id: str, db: Session) -> bool:
    """
    Orchestrates the entire repository parsing and embedding generation pipeline:
    1. Traverses the directory to fetch files and generate folder tree.
    2. Inserts files metadata and raw content into 'repository_files' table.
    3. Runs the AST chunker to split files into logical code chunks, saving to 'code_chunks'.
    4. Generates embeddings and builds a local FAISS index on disk.
    5. Saves matching index row mapping vectors into 'embeddings' table.
    """
    try:
        logger.info(f"Starting full indexing process for repository ID: {repo_id}")
        
        # 1. Fetch repository record
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if not repo:
            logger.error(f"Repository {repo_id} not found in database.")
            return False

        repo.status = "parsing"
        db.commit()

        # 2. Traverse repository codebase on disk
        flat_files, _ = traverse_repo(repo.local_path)
        logger.info(f"Crawler found {len(flat_files)} text files to index.")

        # 3. Store files in database and chunk them
        # Keep track of generated chunk database objects to save on commit
        chunk_db_objects: List[CodeChunk] = []

        for f in flat_files:
            # Detect language from extension map
            ext = f["extension"].lower()
            lang = EXTENSION_MAP.get(ext, "Other")
            
            # Create file database row
            repo_file = RepositoryFile(
                repository_id=repo.id,
                path=f["path"],
                filename=f["filename"],
                extension=f["extension"],
                language=lang,
                size_bytes=f["size_bytes"],
                hash=f["hash"],
                content=f["content"]
            )
            db.add(repo_file)
            db.commit() # Commit to generate repo_file.id
            
            # Generate chunks for this file
            file_chunks = chunk_file(f["content"], f["filename"])
            for ch in file_chunks:
                chunk_obj = CodeChunk(
                    file_id=repo_file.id,
                    repository_id=repo.id,
                    content=ch["content"],
                    start_line=ch["start_line"],
                    end_line=ch["end_line"],
                    type=ch["type"],
                    name=ch.get("name")
                )
                db.add(chunk_obj)
                chunk_db_objects.append(chunk_obj)
                
        # Commit all chunks to generate chunk_obj.id fields
        db.commit()
        logger.info(f"Successfully saved {len(chunk_db_objects)} chunks to SQLite database.")

        if not chunk_db_objects:
            logger.warning("No code chunks generated (possibly empty codebase). Skipping vector store.")
            repo.status = "ready"
            db.commit()
            return True

        # Update repository status to 'indexing'
        repo.status = "indexing"
        db.commit()

        # 4. Gather chunk texts for the FAISS embedding builder
        chunk_texts = [ch.content for ch in chunk_db_objects]
        
        # 5. Build FAISS index on disk
        index_path, vectors, dimension = build_repository_vector_index(repo.id, chunk_texts)
        
        # 6. Insert FAISS row-mapping indexes into the 'embeddings' table
        model_name = settings.EMBEDDING_PROVIDER
        for idx, chunk_db_obj in enumerate(chunk_db_objects):
            emb_record = Embedding(
                chunk_id=chunk_db_obj.id,
                vector_id=str(idx), # Index row ID in the flat FAISS index
                model_name=model_name
            )
            db.add(emb_record)
            
        db.commit()
        logger.info(f"Successfully linked {len(chunk_db_objects)} vector references in database.")
        
        # 7. Complete index pipeline
        repo.status = "ready"
        db.commit()
        logger.info(f"Repository index processing complete for '{repo.name}' (status: ready)")
        return True

    except Exception as e:
        logger.error(f"Failed to index repository {repo_id}: {e}", exc_info=True)
        # Attempt to roll back and set status to error
        try:
            db.rollback()
            repo = db.query(Repository).filter(Repository.id == repo_id).first()
            if repo:
                repo.status = "error"
                db.commit()
        except Exception as db_err:
            logger.error(f"Error during rollback: {db_err}")
        return False
