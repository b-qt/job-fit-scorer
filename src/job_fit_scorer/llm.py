from __future__ import annotations
from typing import TypeVar
from pydantic import BaseModel
from google import genai
from google.genai import types
from ollama import Client as OllamaClient

from .config import (
    GEMINI_API_KEY,
    VISION_MODEL,
    OLLAMA_HOST,
    OLLAMA_VISION_MODEL,
)

T = TypeVar("T", bound=BaseModel)


def _call_gemini(
    prompt: str,
    schema: type[T],
    image_bytes: bytes | None = None,
    mime_type: str = "image/png",
    temperature: float = 0.1,
) -> T:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    client = genai.Client(api_key=GEMINI_API_KEY)
    contents: list = []
    if image_bytes is not None:
        contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
    contents.append(prompt)

    response = client.models.generate_content(
        model=VISION_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema,
            temperature=temperature,
        ),
    )
    if response.parsed is None:
        raise RuntimeError("Gemini returned an empty structured response.")
    return response.parsed


def _call_ollama(
    prompt: str,
    schema: type[T],
    image_bytes: bytes | None = None,
    temperature: float = 0.0,
) -> T:
    client = OllamaClient(host=OLLAMA_HOST)
    message: dict = {
        "role": "user",
        "content": f"{prompt}\n\nReturn the response strictly as valid JSON matching the requested schema.",
    }
    if image_bytes is not None:
        # Ollama's Python SDK accepts raw bytes directly in the 'images' list
        message["images"] = [image_bytes]

    response = client.chat(
        model=OLLAMA_VISION_MODEL,
        messages=[message],
        format=schema.model_json_schema(),
        options={"temperature": temperature},
    )
    return schema.model_validate_json(response.message.content)


def generate_structured(
    prompt: str,
    schema: type[T],
    image_bytes: bytes | None = None,
    mime_type: str = "image/png",
    temperature: float = 0.1,
) -> tuple[T, str]:
    """
    Try Gemini first; fall back to local Ollama on any failure.
    Returns (parsed_model, provider_used).
    """
    gemini_err: Exception | None = None
    if GEMINI_API_KEY:
        try:
            result = _call_gemini(prompt, schema, image_bytes, mime_type, temperature)
            return result, f"gemini ({VISION_MODEL})"
        except Exception as err:
            gemini_err = err

    try:
        result = _call_ollama(prompt, schema, image_bytes, temperature=0.0)
        return result, f"ollama ({OLLAMA_VISION_MODEL})"
    except Exception as ollama_err:
        if gemini_err:
            raise RuntimeError(
                f"Both providers failed. Gemini: {gemini_err} | Ollama: {ollama_err}"
            ) from ollama_err
        raise RuntimeError(
            f"GEMINI_API_KEY is not set and Ollama fallback failed: {ollama_err}"
        ) from ollama_err