from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.recommendations import router
from app.core.config import settings

import psycopg
from app.core.config import settings

app = FastAPI(
    title="Pipocai AI",
    description=(
        "API de recomendação de filmes com Ollama e PostgreSQL."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "X-API-Key",
    ],
)

app.include_router(router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "pipocai-ai",
    }

@app.get("/health/db")
def health_db():
    if not settings.database_url:
        return {
            "status": "error",
            "message": "DATABASE_URL não configurada",
        }

    try:
        with psycopg.connect(
            settings.database_url,
            connect_timeout=5,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        current_database(),
                        current_schema(),
                        COUNT(*)
                    FROM etl_filmes
                """)

                database, schema, total_movies = cur.fetchone()

                cur.execute("""
                    SELECT COUNT(*)
                    FROM etl_filmes f
                    JOIN etl_avaliacoes_filmes a
                        ON a.tconst = f.tconst
                    WHERE f.title_type = 'movie'
                      AND COALESCE(f.is_adult, FALSE) = FALSE
                """)

                total_recommendable = cur.fetchone()[0]

        return {
            "status": "ok",
            "database": database,
            "schema": schema,
            "total_movies": total_movies,
            "movies_with_ratings": total_recommendable,
        }

    except Exception:
        return {
            "status": "error",
            "message": (
                "Falha ao consultar o PostgreSQL. "
                "Confira a conexão e os nomes das tabelas."
            ),
        }