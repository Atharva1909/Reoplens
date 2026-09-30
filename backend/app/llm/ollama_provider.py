"""Ollama LLM integration."""

import logging
import httpx
from typing import AsyncGenerator, Optional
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
            client = ollama.AsyncClient(host=self.host)
            # Lightweight ping
            await client.list()
            return True
        except (httpx.ConnectError, ConnectionError):
            return False
        except Exception as e:
            logger.warning("Ollama availability check failed: %s", e)
            return False
            
    async def generate_response(self, prompt: str, system_prompt: str) -> str:
        """Generate a complete text response."""
        if not await self.is_available():
            return "AI provider is not available. Please ensure Ollama is running."
            
        client = ollama.AsyncClient(host=self.host)
        try:
            response = await client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.get("message", {}).get("content", "")
        except Exception as e:
            logger.error("LLM generation failed: %s", e)
            return f"Error generating response: {str(e)}"
            
    async def stream_response(self, prompt: str, system_prompt: str) -> AsyncGenerator[str, None]:
        """Stream response chunks."""
        if not await self.is_available():
            yield "AI provider is not available. Please ensure Ollama is running."
            return
            
        client = ollama.AsyncClient(host=self.host)
        try:
            stream = await client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                stream=True
            )
            
            async for chunk in stream:
                content = chunk.get("message", {}).get("content")
                if content:
                    yield content
        except Exception as e:
            logger.error("LLM streaming failed: %s", e)
            yield f"\n[Error streaming response: {str(e)}]"
