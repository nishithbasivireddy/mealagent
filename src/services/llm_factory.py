import os

from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import (
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)

load_dotenv()

def get_model():

    api_key = os.getenv("GROQ_API_KEY")

    base_url = os.getenv(
        "GROQ_BASE_URL",
        "https://api.groq.com/openai/v1"
    )

    model_name = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found in environment."
        )

    client = AsyncOpenAI(
        api_key=api_key,
        base_url=base_url,
    )

    set_tracing_disabled(True)

    return OpenAIChatCompletionsModel(
        model=model_name,
        openai_client=client,
    )
