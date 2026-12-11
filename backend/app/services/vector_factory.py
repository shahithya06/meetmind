from functools import lru_cache

from app.core.config import get_settings
from app.services.vector_store import FaissVectorStore


@lru_cache
def get_vector_store() -> FaissVectorStore:
    return FaissVectorStore(get_settings().faiss_index_path)
