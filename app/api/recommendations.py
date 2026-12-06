import hmac

import httpx
import psycopg
from fastapi import APIRouter, Header, HTTPException

from app.core.config import settings
from app.schemas.recommendation import (
    ApiEnvelope,
    MessageRequest,
)
from app.services.recommender import recommend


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
        # Não exponha detalhes internos, URLs privadas ou credenciais.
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