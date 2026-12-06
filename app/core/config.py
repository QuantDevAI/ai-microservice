import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def parse_csv(value: str) -> tuple[str, ...]:
    return tuple(
        item.strip()
        for item in value.split(",")
        if item.strip()
    )


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "")
    ollama_base_url: str = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434",
    ).rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2")
    request_timeout_seconds: float = float(
        os.getenv("REQUEST_TIMEOUT_SECONDS", "90")
    )
    api_key: str = os.getenv("PIPOCAI_API_KEY", "")
    cors_origins: tuple[str, ...] = parse_csv(
        os.getenv(
            "CORS_ORIGINS",
            "http://localhost:8081,http://localhost:19006",
        )
    )


settings = Settings()