import os

from openai import AsyncOpenAI


class OpenAIClient:

    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY environment variable is not configured."
            )

        self.client = AsyncOpenAI(
            api_key=api_key
        )

    async def generate(
        self,
        user_input: str,
    ) -> str:

        response = await self.client.responses.create(
            model=os.getenv(
                "OPENAI_MODEL",
                "gpt-5.6",
            ),
            input=user_input,
        )

        return response.output_text