from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import ChatConfigurationError, ChatServiceError, ConversationalRAGService
from app.services.embeddings import EmbeddingService
from app.services.retrieval import TranscriptRetrievalService
from app.services.vector_factory import get_vector_store

router = APIRouter(prefix="/chat", tags=["chat"])


def get_chat_service() -> ConversationalRAGService:
    settings = get_settings()
    return ConversationalRAGService(
        embedder=EmbeddingService(batch_size=settings.embedding_batch_size),
        retrieval=TranscriptRetrievalService(get_vector_store()),
    )


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    service: ConversationalRAGService = Depends(get_chat_service),
) -> ChatResponse:
    try:
        return await service.answer(db, request)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ChatConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ChatServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally:
        await service.close()

