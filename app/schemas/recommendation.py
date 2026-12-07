from pydantic import BaseModel, ConfigDict, Field, field_validator


class MessageRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=2000)


class MovieRecommendation(BaseModel):
    compatibilityScore: int = Field(ge=0, le=100)
    movieId: str
    reason: str
    title: str
    year: int


class PipocaiMessage(BaseModel):
    createdAt: str
    id: str
    role: str
    text: str
    recommendation: MovieRecommendation | None = None


class ConversationPayload(BaseModel):
    messages: list[PipocaiMessage]
    suggestedPrompts: list[str]


class ApiEnvelope(BaseModel):
    data: ConversationPayload


# NOVOS SCHEMAS

class GenresRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    genres: list[str] = Field(min_length=1, max_length=8)

    @field_validator("genres")
    @classmethod
    def normalize_genres(cls, genres: list[str]) -> list[str]:
        normalized = list(
            dict.fromkeys(
                genre.strip().lower()
                for genre in genres
                if genre.strip()
            )
        )

        if not normalized:
            raise ValueError("Informe pelo menos um gênero válido.")

        return normalized


class CinematicProfile(BaseModel):
    description: str = Field(min_length=1, max_length=500)


class ProfileEnvelope(BaseModel):
    data: CinematicProfile


class RecommendationEnvelope(BaseModel):
    data: MovieRecommendation