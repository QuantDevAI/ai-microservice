import hmac

import httpx
import psycopg
from fastapi import APIRouter, Header, HTTPException

from app.core.config import settings
from app.schemas.recommendation import (
    ApiEnvelope,
    MessageRequest,
    GenresRequest,
    ProfileEnvelope,
    RecommendationEnvelope,
)
from app.services.recommender import recommend
from app.services.profile_service import generate_profile
from app.services.genre_recommender import (
    recommend_favorite_genres,
    recommend_unexpected_genre,
)


router = APIRouter(prefix="/pipocai", tags=["Pipocai"])


def validate_api_key(x_api_key: str | None) -> None:
    # Para desenvolvimento local, uma chave vazia permite acesso.
    # Em ambientes compartilhados, configure PIPOCAI_API_KEY.
    if not settings.api_key:
        return

    if not x_api_key or not hmac.compare_digest(
        x_api_key,
        settings.api_key,
    ):
        raise HTTPException(
            status_code=401,
            detail="Chave de API ausente ou inválida.",
        )


# ENDPOINT EXISTENTE - MANTIDO

@router.post(
    "/conversation/messages",
    response_model=ApiEnvelope,
)
async def send_message(
    request: MessageRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    validate_api_key(x_api_key)

    try:
        payload = await recommend(request.text)
        return {"data": payload}

    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Não foi possível processar a recomendação. "
                "Verifique se o Ollama está funcionando e tente novamente."
            ),
        ) from exc

    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Não foi possível consultar o catálogo de filmes. "
                "Verifique a conexão com o PostgreSQL."
            ),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail="O serviço não está configurado corretamente.",
        ) from exc


# NOVO ENDPOINT 1 - PERSONALIDADE CINEMATOGRÁFICA

@router.post(
    "/profile",
    response_model=ProfileEnvelope,
)
async def cinematic_profile(
    request: GenresRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    validate_api_key(x_api_key)

    try:
        payload = await generate_profile(request.genres)
        return {"data": payload}

    except (httpx.HTTPError, ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível gerar sua personalidade cinematográfica.",
        ) from exc


# NOVO ENDPOINT 2 - FILME DOS GÊNEROS FAVORITOS

@router.post(
    "/recommendations/favorite",
    response_model=RecommendationEnvelope,
)
async def favorite_genre_recommendation(
    request: GenresRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    validate_api_key(x_api_key)

    try:
        payload = await recommend_favorite_genres(request.genres)

        if not payload:
            raise HTTPException(
                status_code=404,
                detail="Nenhum filme encontrado para os gêneros informados.",
            )

        return {"data": payload}

    except HTTPException:
        raise

    except (httpx.HTTPError, ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível gerar a recomendação.",
        ) from exc

    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar o catálogo de filmes.",
        ) from exc


# NOVO ENDPOINT 3 - FILME FORA DA CURVA

@router.post(
    "/recommendations/unexpected",
    response_model=RecommendationEnvelope,
)
async def unexpected_genre_recommendation(
    request: GenresRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    validate_api_key(x_api_key)

    try:
        payload = await recommend_unexpected_genre(request.genres)

        if not payload:
            raise HTTPException(
                status_code=404,
                detail="Nenhum filme fora dos gêneros informados foi encontrado.",
            )

        return {"data": payload}

    except HTTPException:
        raise

    except (httpx.HTTPError, ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível gerar a recomendação fora da curva.",
        ) from exc

    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar o catálogo de filmes.",
        ) from exc