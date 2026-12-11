from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import TranscriptChunk
from app.services.vector_store import FaissVectorStore, VectorHit


class TranscriptRetrievalService:
    """Apply PostgreSQL meeting filters before querying the metadata-free FAISS index."""

    def __init__(self, vector_store: FaissVectorStore) -> None:
        self.vector_store = vector_store

    def search(self, db: Session, query_vector: list[float], limit: int = 10, meeting_id: int | None = None) -> list[VectorHit]:
        allowed: set[int] | None = None
        if meeting_id is not None:
            statement = select(TranscriptChunk.faiss_vector_id).where(
                TranscriptChunk.meeting_id == meeting_id,
                TranscriptChunk.faiss_vector_id.is_not(None),
            )
            allowed = {int(vector_id) for vector_id in db.scalars(statement)}
        return self.vector_store.search(query_vector, limit=limit, allowed_vector_ids=allowed)
