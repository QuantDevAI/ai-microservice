import json
from typing import Any

import httpx

from app.core.config import settings


ALLOWED_GENRES = {
    "action",
    "adventure",
    "animation",
    "biography",
    "comedy",
    "crime",
    "documentary",
    "drama",
    "family",
    "fantasy",
    "film-noir",
    "game-show",
    "history",
    "horror",
    "music",
    "musical",
    "mystery",
    "news",
    "reality-tv",
    "romance",
    "sci-fi",
    "sport",
    "talk-show",
    "thriller",
    "war",
    "western",
}


async def _chat(prompt: str) -> str:
    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Você é o componente de IA do Pipocai, "
                    "um recomendador de filmes. "
                    "Siga o formato JSON solicitado."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
    }

    timeout = httpx.Timeout(settings.request_timeout_seconds)

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()

    content = response.json()["message"]["content"]

    if not isinstance(content, str):
        raise ValueError("O Ollama retornou conteúdo inválido.")

    return content


def _parse_json(content: str) -> dict[str, Any]:
    result = json.loads(content)

    if not isinstance(result, dict):
        raise ValueError("O Ollama não retornou um objeto JSON.")

    return result


async def extract_preferences(text: str) -> dict[str, Any]:
    prompt = f"""
Interprete a preferência de filme a seguir e retorne apenas JSON.

Mensagem do usuário:
{json.dumps(text, ensure_ascii=False)}

Formato obrigatório:
{{
  "genres": ["Sci-Fi", "Drama"],
  "min_rating": 7.0,
  "year_from": null,
  "year_to": null,
  "max_runtime": null
}}

Regras:
- genres deve conter apenas gêneros relevantes e válidos do IMDb.
- Use os nomes de gênero em inglês, como Sci-Fi, Drama, Action,
  Comedy, Horror, Thriller, Romance, Adventure e Animation.
- min_rating deve ser um número entre 0 e 10 ou null.
- year_from e year_to devem ser anos inteiros ou null.
- max_runtime deve ser um número inteiro de minutos ou null.
- Se a mensagem não indicar uma nota mínima, ano ou duração,
  use null para esse filtro.
- Se não houver gênero claro, use uma lista vazia.
- Não invente filtros que não estejam justificados pela mensagem.
- Não inclua explicações fora do JSON.
"""

    data = _parse_json(await _chat(prompt))

    raw_genres = data.get("genres", [])
    if not isinstance(raw_genres, list):
        raw_genres = []

    genres = []
    for genre in raw_genres:
        if isinstance(genre, str):
            normalized = genre.strip().lower()
            if normalized in ALLOWED_GENRES:
                genres.append(normalized)

    def valid_int(value: Any, minimum: int, maximum: int):
        if isinstance(value, bool):
            return None
        if isinstance(value, int) and minimum <= value <= maximum:
            return value
        return None

    raw_rating = data.get("min_rating")
    min_rating = None

    if (
        isinstance(raw_rating, (int, float))
        and not isinstance(raw_rating, bool)
        and 0 <= raw_rating <= 10
    ):
        min_rating = float(raw_rating)

    year_from = valid_int(data.get("year_from"), 1870, 2100)
    year_to = valid_int(data.get("year_to"), 1870, 2100)
    max_runtime = valid_int(data.get("max_runtime"), 1, 600)

    if year_from and year_to and year_from > year_to:
        year_from, year_to = year_to, year_from

    return {
        "genres": list(dict.fromkeys(genres)),
        "min_rating": min_rating,
        "year_from": year_from,
        "year_to": year_to,
        "max_runtime": max_runtime,
    }


async def explain_movies(
    user_text: str,
    movies: list[dict[str, Any]],
) -> dict[str, str]:
    if not movies:
        return {}

    compact_movies = [
        {
            "movieId": str(movie["tconst"]),
            "title": str(movie["primary_title"]),
            "year": movie.get("start_year"),
            "rating": float(movie["average_rating"]),
            "genres": movie.get("genres") or [],
        }
        for movie in movies
    ]

    prompt = f"""
Gere uma justificativa curta em português para cada filme recomendado.

Pedido do usuário:
{json.dumps(user_text, ensure_ascii=False)}

Filmes encontrados no banco:
{json.dumps(compact_movies, ensure_ascii=False, default=str)}

Retorne JSON neste formato:
{{
  "reasons": [
    {{
      "movieId": "ID_EXATO_DO_FILME",
      "reason": "Justificativa curta"
    }}
  ]
}}

Regras:
- Use somente os filmes fornecidos.
- Copie movieId exatamente como aparece na lista.
- Baseie as justificativas no pedido, nos gêneros e na nota fornecida.
- Não invente características do enredo, elenco, prêmios ou críticas.
- Não afirme que um filme é parecido com outro se os dados não
  permitirem sustentar essa conclusão.
- Inclua no máximo um item por filme.
"""

    data = _parse_json(await _chat(prompt))
    raw_reasons = data.get("reasons", [])

    if not isinstance(raw_reasons, list):
        return {}

    valid_ids = {str(movie["tconst"]) for movie in movies}
    reasons: dict[str, str] = {}

    for item in raw_reasons:
        if not isinstance(item, dict):
            continue

        movie_id = item.get("movieId")
        reason = item.get("reason")

        if (
            isinstance(movie_id, str)
            and movie_id in valid_ids
            and isinstance(reason, str)
            and reason.strip()
        ):
            reasons[movie_id] = reason.strip()[:500]

    return reasons

async def generate_cinematic_profile(
    genres: list[str],
) -> str:
    prompt = f"""
Crie uma personalidade cinematográfica para um usuário
do Pipocai com base exclusivamente nos gêneros favoritos.

Gêneros favoritos:
{json.dumps(genres, ensure_ascii=False)}

Retorne somente JSON:
{{
    "description": "Descrição da personalidade cinematográfica."
}}

Regras:
- Escreva em português brasileiro.
- Máximo de 3 linhas.
- Seja criativo, natural e envolvente.
- Descreva o estilo cinematográfico do usuário.
- Não invente informações pessoais.
- Não faça suposições sobre personalidade fora do
  contexto de preferências cinematográficas.
- Evite simplesmente listar os gêneros.
- Não inclua explicações fora do JSON.
"""

    data = _parse_json(await _chat(prompt))

    description = data.get("description")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("O Ollama não gerou uma descrição válida.")

    lines = [
        line.strip()
        for line in description.strip().splitlines()
        if line.strip()
    ]

    return "\n".join(lines[:3])[:500]