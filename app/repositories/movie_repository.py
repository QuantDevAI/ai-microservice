import json
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings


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
        ORDER BY
            a.average_rating DESC,
            a.num_votes DESC NULLS LAST
        LIMIT %s
    """
    params.append(limit)

    with psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
        connect_timeout=10,
    ) as connection:
        rows = connection.execute(query, params).fetchall()

    movies = []

    for row in rows:
        movie = dict(row)

        if isinstance(movie.get("genres"), str):
            try:
                movie["genres"] = json.loads(movie["genres"])
            except json.JSONDecodeError:
                movie["genres"] = []

        movies.append(movie)

    return movies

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
        """,
    ]

    params: list[Any] = [
        [genre.lower() for genre in genres]
    ]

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
        ORDER BY
            a.average_rating DESC,
            a.num_votes DESC NULLS LAST
        LIMIT %s
    """

    params.append(limit)

    with psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
        connect_timeout=10,
    ) as connection:
        rows = connection.execute(query, params).fetchall()

    movies = []

    for row in rows:
        movie = dict(row)

        if isinstance(movie.get("genres"), str):
            try:
                movie["genres"] = json.loads(movie["genres"])
            except json.JSONDecodeError:
                movie["genres"] = []

        movies.append(movie)

    return movies