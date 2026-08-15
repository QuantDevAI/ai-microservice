from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.openai_client import OpenAIClient
from app.security.input_guard import InputGuard
from app.security.output_guard import OutputGuard
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="AI Security Gateway",
    version="0.1.0",
)


input_guard = InputGuard()
output_guard = OutputGuard()
openai_client = OpenAIClient()


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
    )


class ChatResponse(BaseModel):
    response: str
    security: dict


class BlockedResponse(BaseModel):
    error: str
    security: dict


@app.get("/health")
async def health():
    return {
        "status": "ok",
    }


@app.post(
    "/chat",
    response_model=ChatResponse,
)
async def chat(request: ChatRequest):

    # ==========================================
    # 1. INPUT SECURITY
    # ==========================================

    input_result = input_guard.scan(
        request.message
    )

    if not input_result.allowed:
        return {
            "response": "Request blocked by security policy.",
            "security": {
                "stage": "input",
                "llm_called": False,
                **input_result.to_dict(),
            },
        }

    # ==========================================
    # 2. OPENAI
    # ==========================================

    llm_response = await openai_client.generate(
        request.message
    )

    # ==========================================
    # 3. OUTPUT SECURITY
    # ==========================================

    output_result = output_guard.scan(
        llm_response
    )

    if not output_result.allowed:
        return {
            "response": "Response blocked by security policy.",
            "security": {
                "stage": "output",
                "llm_called": True,
                **output_result.to_dict(),
            },
        }

    # ==========================================
    # 4. RETURN SAFE RESPONSE
    # ==========================================

    return {
        "response": llm_response,
        "security": {
            "stage": "complete",
            "llm_called": True,
            "input": input_result.to_dict(),
            "output": output_result.to_dict(),
        },
    }