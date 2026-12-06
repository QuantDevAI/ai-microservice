from pydantic import BaseModel, ConfigDict, Field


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