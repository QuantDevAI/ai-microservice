from fastapi import APIRouter, HTTPException

from app.schemas.common import ApiEnvelope, GenresRequest
from app.schemas.profile import ProfileData
from app.services.profile_service import ProfileService
from app.services.ollama_service import OllamaError

router = APIRouter()


@router.post("/profile", response_model=ApiEnvelope[ProfileData])
async def create_profile(payload: GenresRequest):
    genres = [genre.strip() for genre in payload.genres if genre.strip()]
    if not genres:
        raise HTTPException(status_code=422, detail="Informe ao menos um gênero válido.")

    try:
        description = await ProfileService().describe(genres)
        return {"data": {"description": description}}
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
