from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health", summary="Check API availability")
async def health() -> dict[str, str]:
    """Return process health without exposing infrastructure details."""
    return {"status": "ok"}
