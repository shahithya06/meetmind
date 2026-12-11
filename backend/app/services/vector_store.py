import os
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class VectorHit:
    vector_id: int
    score: float


class FaissUnavailableError(RuntimeError):
    pass


class FaissVectorStore:
    """Persistent cosine-similarity index. PostgreSQL IDs remain authoritative."""

    def __init__(self, index_path: str | Path, dimension: int = 1536) -> None:
        self.path = Path(index_path)
        self.dimension = dimension
        self._index: Any = None
        self._faiss: Any = None
        self._lock = threading.RLock()

    def _load(self) -> None:
        if self._index is not None:
            return
        try:
            import faiss
        except ImportError as exc:
            raise FaissUnavailableError("faiss-cpu is not installed") from exc
        self._faiss = faiss
        if self.path.exists():
            index = faiss.read_index(str(self.path))
            if index.d != self.dimension:
                raise ValueError(f"FAISS index has dimension {index.d}; expected {self.dimension}")
            if not isinstance(index, faiss.IndexIDMap2):
                raise ValueError("FAISS index is not an ID-mapped index")
            self._index = index
        else:
            self._index = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))

    def _persist(self, index: Any) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(f"{self.path.name}.{uuid.uuid4().hex}.tmp")
        try:
            self._faiss.write_index(index, str(temporary))
            os.replace(temporary, self.path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def _vectors(self, vectors: list[list[float]]) -> np.ndarray:
        array = np.asarray(vectors, dtype=np.float32)
        if array.ndim != 2 or array.shape[1] != self.dimension:
            raise ValueError(f"Vectors must have shape (n, {self.dimension})")
        if not np.isfinite(array).all():
            raise ValueError("Vectors contain non-finite values")
        norms = np.linalg.norm(array, axis=1, keepdims=True)
        if np.any(norms == 0):
            raise ValueError("Zero-length vectors cannot be indexed")
        return array / norms

    def add(self, vector_ids: list[int], vectors: list[list[float]]) -> None:
        if len(vector_ids) != len(vectors):
            raise ValueError("vector_ids and vectors must have the same length")
        if not vector_ids:
            return
        with self._lock:
            self._load()
            normalized = self._vectors(vectors)
            candidate = self._faiss.clone_index(self._index)
            candidate.remove_ids(np.asarray(vector_ids, dtype=np.int64))
            candidate.add_with_ids(normalized, np.asarray(vector_ids, dtype=np.int64))
            self._persist(candidate)
            self._index = candidate

    def remove(self, vector_ids: list[int]) -> list[tuple[int, list[float]]]:
        """Remove vectors atomically and return vector values for rollback if needed."""
        if not vector_ids:
            return []
        with self._lock:
            self._load()
            all_ids, all_vectors = self._read_all()
            requested = set(vector_ids)
            snapshots = [(vector_id, vector.tolist()) for vector_id, vector in zip(all_ids, all_vectors) if vector_id in requested]
            candidate = self._faiss.clone_index(self._index)
            candidate.remove_ids(np.asarray(vector_ids, dtype=np.int64))
            self._persist(candidate)
            self._index = candidate
            return snapshots

    def search(self, query_vector: list[float], limit: int = 10, allowed_vector_ids: set[int] | None = None) -> list[VectorHit]:
        if limit < 1:
            return []
        with self._lock:
            self._load()
            query = self._vectors([query_vector])
            if self._index.ntotal == 0:
                return []
            count = self._index.ntotal if allowed_vector_ids is not None else min(limit, self._index.ntotal)
            scores, ids = self._index.search(query, count)
            hits = [VectorHit(int(vector_id), float(score)) for score, vector_id in zip(scores[0], ids[0]) if vector_id >= 0 and (allowed_vector_ids is None or int(vector_id) in allowed_vector_ids)]
            return hits[:limit]

    def vector_ids(self) -> set[int]:
        with self._lock:
            self._load()
            ids, _ = self._read_all()
            return set(ids)

    def prune(self, valid_vector_ids: set[int]) -> list[int]:
        """Remove stale FAISS entries that have no corresponding DB chunk row."""
        stale = sorted(self.vector_ids() - valid_vector_ids)
        self.remove(stale)
        return stale

    def _read_all(self) -> tuple[list[int], np.ndarray]:
        if self._index.ntotal == 0:
            return [], np.empty((0, self.dimension), dtype=np.float32)
        scores, ids = self._index.search(np.eye(1, self.dimension, dtype=np.float32), self._index.ntotal)
        del scores
        vectors = np.empty((len(ids[0]), self.dimension), dtype=np.float32)
        for row, vector_id in enumerate(ids[0]):
            vectors[row] = self._index.reconstruct(int(vector_id))
        return [int(value) for value in ids[0] if value >= 0], vectors
