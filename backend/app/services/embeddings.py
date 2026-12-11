import asyncio
from collections.abc import Sequence

from openai import AsyncOpenAI

from app.core.config import get_settings


class EmbeddingConfigurationError(RuntimeError):
    pass


class EmbeddingService:
    """OpenAI embeddings client; credentials are read only from server settings."""

    model = "text-embedding-3-small"

    def __init__(self, api_key: str | None = None, batch_size: int | None = None) -> None:
        settings = get_settings()
        configured_key = settings.openai_api_key.get_secret_value() if settings.openai_api_key else None
        self.api_key = api_key if api_key is not None else configured_key
        self.batch_size = batch_size or settings.embedding_batch_size

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not self.api_key:
            raise EmbeddingConfigurationError("OPENAI_API_KEY is not configured")
        if not texts:
            return []
        client = AsyncOpenAI(api_key=self.api_key, max_retries=3, timeout=45.0)
        vectors: list[list[float]] = []
        try:
            for offset in range(0, len(texts), self.batch_size):
                batch = list(texts[offset : offset + self.batch_size])
                response = await client.embeddings.create(model=self.model, input=batch)
                vectors.extend([item.embedding for item in sorted(response.data, key=lambda item: item.index)])
        finally:
            await client.close()
        if len(vectors) != len(texts):
            raise RuntimeError("Embedding service returned an unexpected number of vectors")
        return vectors

    def embed_sync(self, texts: Sequence[str]) -> list[list[float]]:
        """Convenience entry point for synchronous indexing and offline checks."""
        return asyncio.run(self.embed(texts))
