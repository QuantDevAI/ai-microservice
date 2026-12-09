
import json
import random
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


def _normalize_movies(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    movies = []

    for row in rows:
        movie = dict(row)

        if isinstance(movie.get("genres"), str):
            try:
                movie["genres"] = json.loads(movie["genres"])
            except json.JSONDecodeError:
                movie["genres"] = []

        if not isinstance(movie.get("genres"), list):
            movie["genres"] = []

        movies.append(movie)

    return movies


def _weighted_random_selection(
    movies: list[dict[str, Any]],
    limit: int,
    rating_weight: float = 0.65,
    popularity_weight: float = 0.35,
) -> list[dict[str, Any]]:
    """
    Seleciona filmes aleatoriamente, favorecendo qualidade e popularidade.
    """

    if not movies or limit <= 0:
        return []

    max_votes = max(
        (movie.get("num_votes") or 0 for movie in movies),
        default=1,
    )

    for movie in movies:
        rating = float(movie.get("average_rating") or 0)
        votes = int(movie.get("num_votes") or 0)

        normalized_rating = max(0.0, min(rating / 10, 1.0))

        normalized_popularity = (
            (votes / max_votes) ** 0.5 if max_votes > 0 else 0
        )

        score = (
            normalized_rating * rating_weight
            + normalized_popularity * popularity_weight
        )

        # Variação aleatória controlada de 15%
        movie["_selection_weight"] = max(
            score * random.uniform(0.85, 1.15),
            0.001,
        )

    selected = []
    remaining = movies.copy()

    for _ in range(min(limit, len(remaining))):
        weights = [
            movie["_selection_weight"]
            for movie in remaining
        ]

        chosen = random.choices(
            remaining,
            weights=weights,
            k=1,
        )[0]

        selected.append(chosen)
        remaining.remove(chosen)

    for movie in selected:
        movie.pop("_selection_weight", None)

    return selected


def get_candidate_movies(
    genres: list[str],
    min_rating: float | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    max_runtime: int | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:

    if not settings.database_url:
        raise RuntimeError("DATABASE_URL não configurada.")

    conditions = [
        "f.title_type = 'movie'",
        "COALESCE(f.is_adult, FALSE) = FALSE",
        "f.primary_title IS NOT NULL",
        "a.average_rating IS NOT NULL",
    ]

    params: list[Any] = []

    if genres:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM jsonb_array_elements_text(
                    CASE
                        WHEN jsonb_typeof(f.genres) = 'array'
                        THEN f.genres
                        ELSE '[]'::jsonb
                    END
                ) AS genre(value)
                WHERE LOWER(genre.value) = ANY(%s)
            )
            """
        )
        params.append([genre.lower() for genre in genres])

    if min_rating is not None:
        conditions.append("a.average_rating >= %s")
        params.append(min_rating)

    if year_from is not None:
        conditions.append("f.start_year >= %s")
        params.append(year_from)

    if year_to is not None:
        conditions.append("f.start_year <= %s")
        params.append(year_to)

    if max_runtime is not None:
        conditions.append("f.runtime_minutes <= %s")
        params.append(max_runtime)

    query = f"""
        SELECT
            f.tconst,
            f.primary_title,
            f.start_year,
            f.runtime_minutes,
            f.genres,
            a.average_rating,
            a.num_votes
        FROM etl_filmes AS f
        INNER JOIN etl_avaliacoes_filmes AS a
            ON a.tconst = f.tconst
        WHERE {" AND ".join(conditions)}
        ORDER BY a.num_votes DESC NULLS LAST
        LIMIT %s
    """

    # Busca um conjunto maior para permitir variedade.
    params.append(max(limit * 5, 100))

    with psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
        connect_timeout=10,
    ) as connection:
        rows = connection.execute(query, params).fetchall()

    movies = _normalize_movies(rows)

    return _weighted_random_selection(
        movies,
        limit,
    )


def get_candidate_movies_outside_genres(
    genres: list[str],
    limit: int = 30,
) -> list[dict[str, Any]]:

    if not settings.database_url:
        raise RuntimeError("DATABASE_URL não configurada.")

    conditions = [
        "f.title_type = 'movie'",
        "COALESCE(f.is_adult, FALSE) = FALSE",
        "f.primary_title IS NOT NULL",
        "a.average_rating IS NOT NULL",
        "a.average_rating >= %s",
        "COALESCE(a.num_votes, 0) >= %s",
    ]

    params: list[Any] = [
        6.5,
        100,
    ]

    if genres:
        conditions.append(
            """
            NOT EXISTS (
                SELECT 1
                FROM jsonb_array_elements_text(
                    CASE
                        WHEN jsonb_typeof(f.genres) = 'array'
                        THEN f.genres
                        ELSE '[]'::jsonb
                    END
                ) AS genre(value)
                WHERE LOWER(genre.value) = ANY(%s)
            )
            """
        )

        params.append([genre.lower() for genre in genres])

    query = f"""
        SELECT
            f.tconst,
            f.primary_title,
            f.start_year,
            f.runtime_minutes,
            f.genres,
            a.average_rating,
            a.num_votes
        FROM etl_filmes AS f
        INNER JOIN etl_avaliacoes_filmes AS a
            ON a.tconst = f.tconst
        WHERE {" AND ".join(conditions)}
        ORDER BY a.num_votes DESC NULLS LAST
        LIMIT %s
    """

    params.append(max(limit * 10, 150))

    with psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
        connect_timeout=10,
    ) as connection:
        rows = connection.execute(query, params).fetchall()

    movies = _normalize_movies(rows)

    return _weighted_random_selection(
        movies,
        limit,
        rating_weight=0.75,
        popularity_weight=0.25,
    )
