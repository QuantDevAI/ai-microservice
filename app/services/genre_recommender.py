from typing import Any

from app.repositories.movie_repository import (
    get_candidate_movies,
    get_candidate_movies_outside_genres,
)
from app.services.ollama_service import explain_movies
from app.services.recommender import (
    compatibility_score,
    fallback_reason,
)


async def _build_recommendation(
    movies: list[dict[str, Any]],
    genres: list[str],
) -> dict[str, Any] | None:
    if not movies:
        return None

    # O PostgreSQL já ordena os candidatos por avaliação
    # e quantidade de votos.
    selected = movies[0]

    movie_id = str(selected["tconst"])

    try:
        reasons = await explain_movies(
            f"Os gêneros favoritos do usuário são: {', '.join(genres)}",
            [selected],
        )
    except Exception:
        reasons = {}

    year = selected.get("start_year")

    return {
        "movieId": movie_id,
        "title": str(selected["primary_title"]),
        "year": int(year) if year is not None else 0,
        "compatibilityScore": compatibility_score(selected),
        "reason": reasons.get(
            movie_id,
            fallback_reason(selected),
        ),
    }


async def recommend_favorite_genres(
    genres: list[str],
) -> dict[str, Any] | None:
    movies = get_candidate_movies(
        genres=genres,
        limit=30,
    )

    return await _build_recommendation(movies, genres)


async def recommend_unexpected_genre(
    genres: list[str],
) -> dict[str, Any] | None:
    movies = get_candidate_movies_outside_genres(
        genres=genres,
        limit=30,
    )

    return await _build_recommendation(movies, genres)