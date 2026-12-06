from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.repositories.movie_repository import get_candidate_movies
from app.schemas.recommendation import (
    ConversationPayload,
    MovieRecommendation,
    PipocaiMessage,
)
from app.services.ollama_service import (
    explain_movies,
    extract_preferences,
)

import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True,
)

logger = logging.getLogger("pipocai")

SUGGESTED_PROMPTS = [
    "Quero um filme de ficção científica com uma história inteligente",
    "Me recomende uma comédia para assistir hoje",
    "Quero um suspense com uma nota alta",
    "Sugira um filme de até duas horas",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def compatibility_score(movie: dict[str, Any]) -> int:
    rating = float(movie.get("average_rating") or 0)
    votes = int(movie.get("num_votes") or 0)

    # A nota contribui com até 80 pontos.
    score = (rating / 10) * 80

    # A quantidade de votos contribui com até 20 pontos.
    # Isso evita tratar filmes com poucos votos como igualmente confiáveis.
    import math

    vote_score = min(20, math.log10(max(votes, 1)) * 5)
    return max(0, min(100, round(score + vote_score)))


def fallback_reason(movie: dict[str, Any]) -> str:
    rating = movie.get("average_rating")
    genres = movie.get("genres") or []

    genre_text = ", ".join(genres[:3]) if genres else "gêneros não informados"

    return (
        f"Tem avaliação {rating}/10 no catálogo e inclui "
        f"{genre_text}. Compare esses dados com suas preferências."
    )


async def recommend(text: str) -> ConversationPayload:
    preferences = await extract_preferences(text)

    
    logger.info("Mensagem recebida: %s", text)
    logger.info("Preferências extraídas: %s", preferences)

    movies = get_candidate_movies(
        genres=preferences["genres"],
        min_rating=preferences["min_rating"],
        year_from=preferences["year_from"],
        year_to=preferences["year_to"],
        max_runtime=preferences["max_runtime"],
        limit=30,
    )

    logger.info("Quantidade de filmes encontrados: %s", len(movies))
    logger.info("IDs dos filmes: %s", [m["tconst"] for m in movies[:5]])

    # Se os filtros forem muito restritivos, tente ampliar a busca.
    if not movies and (
        preferences["min_rating"] is not None
        or preferences["year_from"] is not None
        or preferences["year_to"] is not None
        or preferences["max_runtime"] is not None
    ):
        movies = get_candidate_movies(
            genres=preferences["genres"],
            min_rating=None,
            year_from=None,
            year_to=None,
            max_runtime=None,
            limit=30,
        )


    # O banco já ordena por nota e quantidade de votos.
    selected = movies[:5]

    reasons: dict[str, str] = {}
    if selected:
        try:
            reasons = await explain_movies(text, selected)
        except Exception:
            # Uma falha na geração das justificativas não invalida
            # filmes já encontrados no banco.
            reasons = {}

    timestamp = now_iso()

    messages = [
        PipocaiMessage(
            id=str(uuid4()),
            createdAt=timestamp,
            role="user",
            text=text,
        )
    ]

    if not selected:
        response_text = (
            "Não encontrei filmes que correspondam aos filtros "
            "identificados. Tente flexibilizar o gênero, a nota "
            "mínima ou o período."
        )

        messages.append(
            PipocaiMessage(
                id=str(uuid4()),
                createdAt=now_iso(),
                role="assistant",
                text=response_text,
            )
        )
    else:
        response_text = (
            f"Encontrei {len(selected)} filme(s) para você. "
            "Confira as sugestões e suas justificativas."
        )

        messages.append(
            PipocaiMessage(
                id=str(uuid4()),
                createdAt=now_iso(),
                role="assistant",
                text=response_text,
            )
        )

        for movie in selected:
            movie_id = str(movie["tconst"])
            title = str(movie["primary_title"])
            year = movie.get("start_year")

            messages.append(
                PipocaiMessage(
                    id=str(uuid4()),
                    createdAt=now_iso(),
                    role="assistant",
                    text=f"Minha sugestão: {title}",
                    recommendation=MovieRecommendation(
                        movieId=movie_id,
                        title=title,
                        year=int(year) if year is not None else 0,
                        compatibilityScore=compatibility_score(movie),
                        reason=reasons.get(
                            movie_id,
                            fallback_reason(movie),
                        ),
                    ),
                )
            )

    return ConversationPayload(
        messages=messages,
        suggestedPrompts=SUGGESTED_PROMPTS,
    )