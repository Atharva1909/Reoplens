"""Ollama LLM integration."""

import logging
from typing import AsyncGenerator

import httpx

try:
    import ollama
except ImportError:
    ollama = None

from app.config import settings

logger = logging.getLogger(__name__)


class OllamaProvider:
    """Provides LLM completions via local Ollama."""

    def __init__(self):
        self.host = settings.ollama_base_url
        self.model = settings.ollama_model

    async def is_available(self) -> bool:
        """Check if Ollama is running and model is available."""
        if ollama is None:
            return False

        try:
            client = ollama.AsyncClient(host=self.host, timeout=150)
            # Lightweight ping
            models = await client.list()
            return any(m.model == self.model for m in models.models)
        except (httpx.ConnectError, ConnectionError):
            return False
        except Exception as e:
            logger.warning("Ollama availability check failed: %s", e)
            return False

    async def generate_response(self, prompt: str, system_prompt: str) -> str:
        """Generate a complete text response."""
        if ollama is None:
            return "AI provider is not available."

        client = ollama.AsyncClient(host=self.host, timeout=150)
        try:
            response = await client.chat(
                model=self.model,
                options={"temperature": 0, "num_predict": 280},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
            )
            return response.get("message", {}).get("content", "")
        except Exception as e:
            logger.error("LLM generation failed: %s", e)
            return f"Error generating response: {str(e)}"

    async def stream_response(
        self, prompt: str, system_prompt: str
    ) -> AsyncGenerator[str, None]:
        """Stream response chunks."""
        if not await self.is_available():
            yield "AI provider is not available. Please ensure Ollama is running."
            return

        client = ollama.AsyncClient(host=self.host, timeout=150)
        try:
            stream = await client.chat(
                model=self.model,
                options={"temperature": 0, "num_predict": 280},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                stream=True,
            )

            async for chunk in stream:
                content = chunk.get("message", {}).get("content")
                if content:
                    yield content
        except Exception as e:
            logger.error("LLM streaming failed: %s", e)
            yield f"\n[Error streaming response: {str(e)}]"
