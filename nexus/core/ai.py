"""AI module — dispatch queries to Ollama or OpenAI for AI-powered answers."""

import logging
from typing import Optional

import httpx

from nexus.config import settings

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 60.0


async def query_ollama(prompt: str, model: str = "llama3") -> dict:
    """Query a local Ollama instance for an AI response.

    Args:
        prompt: The prompt to send to the model.
        model: The Ollama model name.

    Returns:
        dict with keys: answer, model, provider, error
    """
    result = {
        "answer": "",
        "model": model,
        "provider": "ollama",
        "error": None,
    }

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                f"{settings.OLLAMA_URL}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()
            result["answer"] = data.get("response", "").strip()
            return result

    except httpx.TimeoutException:
        logger.error("Ollama request timed out")
        result["error"] = "AI request timed out. The model may be loading."
    except httpx.ConnectError:
        logger.error("Cannot connect to Ollama at %s", settings.OLLAMA_URL)
        result["error"] = "Cannot connect to AI service. Is Ollama running?"
    except httpx.HTTPStatusError as e:
        logger.error("Ollama HTTP error: %s", e.response.status_code)
        result["error"] = f"AI service returned error {e.response.status_code}"
    except Exception as e:
        logger.error("Ollama error: %s", e)
        result["error"] = str(e)

    return result


async def query_openai(
    prompt: str,
    api_key: str,
    model: str = "gpt-4o-mini",
) -> dict:
    """Query the OpenAI API for an AI response.

    Args:
        prompt: The prompt to send to the model.
        api_key: The OpenAI API key.
        model: The OpenAI model name.

    Returns:
        dict with keys: answer, model, provider, error
    """
    result = {
        "answer": "",
        "model": model,
        "provider": "openai",
        "error": None,
    }

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a helpful search assistant. "
                                "Provide concise, accurate answers based on the context given. "
                                "If you are unsure, say so."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "max_tokens": 1024,
                    "temperature": 0.3,
                },
            )
            response.raise_for_status()
            data = response.json()
            choices = data.get("choices", [])
            if choices:
                result["answer"] = choices[0]["message"]["content"].strip()
            return result

    except httpx.TimeoutException:
        logger.error("OpenAI request timed out")
        result["error"] = "AI request timed out."
    except httpx.HTTPStatusError as e:
        logger.error("OpenAI HTTP error: %s", e.response.status_code)
        if e.response.status_code == 401:
            result["error"] = "Invalid OpenAI API key."
        elif e.response.status_code == 429:
            result["error"] = "OpenAI rate limit exceeded. Try again later."
        else:
            result["error"] = f"OpenAI returned error {e.response.status_code}"
    except Exception as e:
        logger.error("OpenAI error: %s", e)
        result["error"] = str(e)

    return result


async def get_ai_answer(query: str, context: str = "") -> dict:
    """Dispatch an AI query to the configured provider.

    Args:
        query: The user's question.
        context: Optional search result context to include in the prompt.

    Returns:
        dict with keys: answer, model, provider, error
    """
    prompt_parts = []
    if context:
        prompt_parts.append(f"Based on the following search results:\n\n{context}\n\n")
    prompt_parts.append(f"Question: {query}")
    prompt = "\n".join(prompt_parts)

    provider = settings.AI_PROVIDER.lower()

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            return {
                "answer": "",
                "model": "gpt-4o-mini",
                "provider": "openai",
                "error": "OpenAI API key not configured.",
            }
        return await query_openai(prompt, settings.OPENAI_API_KEY)
    else:
        return await query_ollama(prompt)
