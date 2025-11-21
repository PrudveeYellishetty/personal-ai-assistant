"""Ollama API integration service."""

import httpx
import json
from typing import AsyncIterator, List, Dict, Optional
from backend.utils.config import settings, get_ollama_url, load_system_prompt


class OllamaService:
    """Service for interacting with Ollama API."""
    
    def __init__(self):
        self.base_url = settings.ollama_host
        self.current_model = settings.default_model
        self.temperature = settings.temperature
        self.system_prompt = load_system_prompt()
    
    async def generate(
        self,
        prompt: str,
        context_messages: Optional[List[Dict[str, str]]] = None,
        stream: bool = False
    ) -> Dict | AsyncIterator[str]:
        """
        Generate a response from Ollama.
        
        Args:
            prompt: User's message
            context_messages: Previous conversation messages
            stream: Whether to stream the response
        
        Returns:
            Full response dict or async iterator of response chunks
        """
        url = get_ollama_url("api/generate")
        
        # Build the full prompt with context
        full_prompt = self._build_prompt(prompt, context_messages)
        
        payload = {
            "model": self.current_model,
            "prompt": full_prompt,
            "stream": stream,
            "options": {
                "temperature": self.temperature
            }
        }
        
        if stream:
            return self._stream_response(url, payload)
        else:
            return await self._get_response(url, payload)
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False
    ) -> Dict | AsyncIterator[str]:
        """
        Use Ollama's chat API endpoint.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
        
        Returns:
            Full response dict or async iterator of response chunks
        """
        url = get_ollama_url("api/chat")
        
        # Prepend system message
        chat_messages = [
            {"role": "system", "content": self.system_prompt}
        ] + messages
        
        payload = {
            "model": self.current_model,
            "messages": chat_messages,
            "stream": stream,
            "options": {
                "temperature": self.temperature
            }
        }
        
        if stream:
            return self._stream_response(url, payload)
        else:
            return await self._get_response(url, payload)
    
    def _build_prompt(
        self,
        current_prompt: str,
        context_messages: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """Build a complete prompt with system prompt and context."""
        parts = [f"System: {self.system_prompt}\n"]
        
        if context_messages:
            for msg in context_messages:
                role = msg["role"].capitalize()
                content = msg["content"]
                parts.append(f"{role}: {content}\n")
        
        parts.append(f"User: {current_prompt}\nAssistant:")
        
        return "\n".join(parts)
    
    async def _get_response(self, url: str, payload: Dict) -> Dict:
        """Get a non-streaming response."""
        # Set very high timeout - Ollama can take a long time, especially on first run
        timeout = httpx.Timeout(300.0, connect=10.0, read=300.0, write=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()
    
    async def _stream_response(self, url: str, payload: Dict) -> AsyncIterator[str]:
        """Stream response chunks."""
        # For streaming, we need longer read timeout but quick connection
        # connect: 10s (should be fast), read: 600s (10min for slow generation)
        timeout = httpx.Timeout(600.0, connect=10.0, read=600.0, write=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            chunk = json.loads(line)
                            if "response" in chunk:
                                yield chunk["response"]
                            elif "message" in chunk and "content" in chunk["message"]:
                                yield chunk["message"]["content"]
                        except json.JSONDecodeError:
                            continue
    
    async def list_models(self) -> List[Dict]:
        """List available Ollama models."""
        url = get_ollama_url("api/tags")
        
        timeout = httpx.Timeout(30.0, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
    
    def set_model(self, model_name: str):
        """Switch the active model."""
        self.current_model = model_name
    
    def set_temperature(self, temperature: float):
        """Set the temperature for generation."""
        self.temperature = max(0.0, min(2.0, temperature))
    
    def reload_system_prompt(self):
        """Reload system prompt from file."""
        self.system_prompt = load_system_prompt()


# Global service instance
ollama_service = OllamaService()
