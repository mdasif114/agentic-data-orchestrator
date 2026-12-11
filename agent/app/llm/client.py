from google import genai
from google.genai import types

# from openai import OpenAI

from app.config import settings


def create_client() -> genai.Client:
    api_key = settings.gemini_api_key

    if not api_key or not api_key.get_secret_value().strip():
        raise ValueError("GEMINI_API_KEY is missing")

    return genai.Client(
        api_key=api_key.get_secret_value(),
        http_options=types.HttpOptions(
            timeout=15000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


# * Generates a response from the Gemini model using the provided client and prompt.
# * contents=prompt, it means every request contains only the latest prompt,
# * and the model does not have any memory of previous prompts.
# * This is a stateless approach, where each request is treated independently.
# * @param client The Gemini client.
# * @param prompt The user's prompt.
# * @return The generated response.
def generate_response(client: genai.Client, prompt: str) -> str:
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
        ),
    )

    usage = response.usage_metadata
    if usage:
        print(f"Input tokens: {usage.prompt_token_count}")
        print(f"Thinking tokens: {usage.thoughts_token_count}")
        print(f"Output tokens: {usage.candidates_token_count}")

    if not response.text:
        raise RuntimeError("Gemini returned an empty response")

    return response.text


# OpenAI implementation
#
# def create_client() -> OpenAI:
#     return OpenAI(
#         api_key=settings.openai_api_key.get_secret_value(),
#         timeout=15.0,
#         max_retries=0,
#     )
#
#
# def generate_response(client: OpenAI, prompt: str) -> str:
#     response = client.responses.create(
#         model=settings.openai_model,
#         input=prompt,
#     )
#     return response.output_text
