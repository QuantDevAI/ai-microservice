from app.services.ollama_service import generate_cinematic_profile


async def generate_profile(genres: list[str]) -> dict:
    description = await generate_cinematic_profile(genres)

    return {
        "description": description,
    }