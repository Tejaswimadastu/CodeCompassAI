import os
import numpy as np
import faiss
from typing import List, Dict, Any, Tuple
from app.config.config import settings
from app.utils.logger import logger

class MockEmbeddings:
    """Fallback embedding generator for offline testing without API keys."""
    def __init__(self, dimension: int = 1536):
        self.dimension = dimension

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        results = []
        for text in texts:
            # Deterministic seed using string hashing to simulate similar vectors for similar content lengths
            seed_val = sum(ord(char) for char in text) % 4294967291
            rng = np.random.default_rng(seed=seed_val)
            vec = rng.normal(size=self.dimension)
            vec = vec / np.linalg.norm(vec)
            results.append(vec.tolist())
        return results

    def embed_query(self, text: str) -> List[float]:
        seed_val = sum(ord(char) for char in text) % 4294967291
        rng = np.random.default_rng(seed=seed_val)
        vec = rng.normal(size=self.dimension)
        vec = vec / np.linalg.norm(vec)
        return vec.tolist()

def get_embeddings_model() -> Any:
    """Instantiates embedding model based on configured .env settings."""
    provider = settings.EMBEDDING_PROVIDER.lower()
    model_name = settings.EMBEDDING_MODEL

    logger.info(f"Initializing embedding provider: {provider} (model: {model_name})")

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            logger.warning("OPENAI_API_KEY not found in env. Falling back to MockEmbeddings.")
            return MockEmbeddings(dimension=1536)
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=model_name or "text-embedding-3-small",
            openai_api_key=settings.OPENAI_API_KEY
        )
    elif provider == "gemini":
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not found in env. Falling back to MockEmbeddings.")
            return MockEmbeddings(dimension=768)
        from langchain_google_genai import GoogleGenAIEmbeddings
        return GoogleGenAIEmbeddings(
            model=model_name or "models/text-embedding-004",
            google_api_key=settings.GEMINI_API_KEY
        )
    elif provider == "ollama":
        from langchain_community.embeddings import OllamaEmbeddings
        return OllamaEmbeddings(
            model=model_name or "nomic-embed-text",
            base_url=settings.OLLAMA_BASE_URL or "http://localhost:11434"
        )
    else:
        logger.warning(f"Unknown embedding provider '{provider}'. Falling back to MockEmbeddings.")
        return MockEmbeddings(dimension=1536)

def get_indices_dir() -> str:
    """Get absolute path to local FAISS indices storage directory."""
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "indices"))
    os.makedirs(path, exist_ok=True)
    return path

def build_repository_vector_index(repo_id: str, chunk_texts: List[str]) -> Tuple[str, List[List[float]], int]:
    """
    1. Computes vector embeddings for a list of chunk texts.
    2. Builds a flat IP (Inner Product) FAISS index.
    3. Normalizes all vectors to align Inner Product search with Cosine Similarity.
    4. Saves the index to disk under vector_store/indices/{repo_id}.index.
    """
    embedder = get_embeddings_model()
    
    # Generate vectors
    logger.info(f"Computing embeddings for {len(chunk_texts)} chunks...")
    vectors_list = embedder.embed_documents(chunk_texts)
    vectors = np.array(vectors_list, dtype=np.float32)
    
    # Normalize vectors in-place for Cosine Similarity Inner Product search
    faiss.normalize_L2(vectors)
    
    # Initialize FAISS Index
    dimension = vectors.shape[1]
    logger.info(f"Creating FAISS IndexFlatIP. Dimension: {dimension}")
    index = faiss.IndexFlatIP(dimension)
    
    # Add vectors to index
    index.add(vectors)
    
    # Write index to disk
    indices_dir = get_indices_dir()
    index_path = os.path.join(indices_dir, f"{repo_id}.index")
    faiss.write_index(index, index_path)
    logger.info(f"Saved FAISS index to {index_path}")
    
    # Return path, normalized vector values, and dimension
    return index_path, vectors.tolist(), dimension

def query_repository_vector_index(repo_id: str, query_text: str, k: int = 5) -> List[Tuple[int, float]]:
    """
    Queries the FAISS index of a repository with a query string.
    Returns a list of tuples: [(faiss_row_id, score_similarity)].
    """
    indices_dir = get_indices_dir()
    index_path = os.path.join(indices_dir, f"{repo_id}.index")
    
    if not os.path.exists(index_path):
        logger.error(f"Vector index not found at {index_path}")
        return []
        
    # Read index from disk
    index = faiss.read_index(index_path)
    
    # Generate query vector
    embedder = get_embeddings_model()
    query_vector_list = embedder.embed_query(query_text)
    query_vector = np.array([query_vector_list], dtype=np.float32)
    
    # Normalize query vector for Cosine Similarity Inner Product search
    faiss.normalize_L2(query_vector)
    
    # Run search
    scores, indices = index.search(query_vector, k)
    
    results: List[Tuple[int, float]] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx != -1:
            results.append((int(idx), float(score)))
            
    return results

def delete_repository_vector_index(repo_id: str) -> None:
    """Removes the FAISS index file on disk for a deleted repository."""
    indices_dir = get_indices_dir()
    index_path = os.path.join(indices_dir, f"{repo_id}.index")
    if os.path.exists(index_path):
        try:
            os.remove(index_path)
            logger.info(f"Deleted FAISS index file: {index_path}")
        except Exception as e:
            logger.error(f"Failed to delete FAISS index {index_path}: {e}")
