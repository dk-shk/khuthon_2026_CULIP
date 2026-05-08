import json
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from google.oauth2.service_account import Credentials
from app.core.config import settings


_initialized = False


def _ensure_init():
    global _initialized

    if _initialized:
        return

    credentials = Credentials.from_service_account_file(
        settings.GOOGLE_APPLICATION_CREDENTIALS,
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    vertexai.init(
        project=settings.VERTEX_PROJECT_ID,
        location=settings.VERTEX_LOCATION,
        credentials=credentials,
    )
    _initialized = True


async def call_claude(system_prompt: str, user_message: str) -> str:
    _ensure_init()
    model = GenerativeModel(
        "gemini-2.5-flash",
        system_instruction=system_prompt,
        generation_config=GenerationConfig(max_output_tokens=4096),
    )
    response = await model.generate_content_async(user_message)
    return response.text


async def call_claude_json(system_prompt: str, user_message: str) -> dict:
    text = await call_claude(system_prompt, user_message)
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return json.loads(text.strip())
