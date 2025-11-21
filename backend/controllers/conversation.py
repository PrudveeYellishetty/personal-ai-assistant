"""Conversation controller managing chat logic."""

from typing import Dict, AsyncIterator
from backend.services.ollama import ollama_service
from backend.utils.memory import memory
from backend.services.rag import rag_service


class ConversationController:
    """Handles conversation flow and coordination between services."""
    
    def __init__(self):
        self.ollama = ollama_service
        self.memory = memory
        self.rag = rag_service
    
    async def process_message(
        self,
        user_message: str,
        stream: bool = False,
        use_chat_api: bool = True,
        use_rag: bool = True
    ) -> Dict | AsyncIterator[str]:
        """
        Process a user message and generate a response.
        
        Args:
            user_message: The user's message
            stream: Whether to stream the response
            use_chat_api: Use Ollama's chat API (recommended) vs generate API
            use_rag: Whether to use RAG for context retrieval
        
        Returns:
            Response dict or async iterator of chunks
        """
        # Add user message to memory
        self.memory.add_message("user", user_message)
        
        # Get RAG context if enabled and documents exist
        rag_context = ""
        if use_rag and self.rag.collection.count() > 0:
            rag_context = self.rag.get_context_for_query(user_message, n_results=3)
        
        # Build the enhanced prompt with RAG context
        if rag_context:
            enhanced_message = f"{rag_context}\n\nUser Question: {user_message}\n\nPlease answer based on the retrieved context above."
        else:
            enhanced_message = user_message
        
        # Get conversation context
        context = self.memory.get_context_messages()
        
        # Replace the last user message with enhanced version
        if context and context[-1]['role'] == 'user':
            context[-1]['content'] = enhanced_message
        
        # Generate response
        if use_chat_api:
            result = await self.ollama.chat(
                messages=[{"role": msg["role"], "content": msg["content"]} 
                         for msg in context],
                stream=stream
            )
        else:
            result = await self.ollama.generate(
                prompt=enhanced_message,
                context_messages=context[:-1] if context else None,  # Exclude current message
                stream=stream
            )
        
        # Handle non-streaming response
        if not stream:
            assistant_message = self._extract_message(result, use_chat_api)
            self.memory.add_message("assistant", assistant_message)
            return {
                "message": assistant_message,
                "model": self.ollama.current_model,
                "done": True,
                "rag_used": bool(rag_context)
            }
        
        # Return stream iterator (memory will be updated after stream completes)
        return result
    
    async def process_message_stream(
        self,
        user_message: str,
        use_chat_api: bool = True,
        use_rag: bool = True
    ) -> AsyncIterator[str]:
        """
        Process a message and stream the response, updating memory after completion.
        
        Args:
            user_message: The user's message
            use_chat_api: Use Ollama's chat API vs generate API
            use_rag: Whether to use RAG for context retrieval
        
        Yields:
            Response chunks
        """
        # Add user message to memory
        self.memory.add_message("user", user_message)
        
        # Get RAG context if enabled
        rag_context = ""
        if use_rag and self.rag.collection.count() > 0:
            rag_context = self.rag.get_context_for_query(user_message, n_results=3)
        
        # Build enhanced prompt
        if rag_context:
            enhanced_message = f"{rag_context}\n\nUser Question: {user_message}\n\nPlease answer based on the retrieved context above."
        else:
            enhanced_message = user_message
        
        # Get conversation context
        context = self.memory.get_context_messages()
        
        # Replace last user message with enhanced version
        if context and context[-1]['role'] == 'user':
            context[-1]['content'] = enhanced_message
        
        # Generate streaming response
        if use_chat_api:
            stream = await self.ollama.chat(
                messages=[{"role": msg["role"], "content": msg["content"]} 
                         for msg in context],
                stream=True
            )
        else:
            stream = await self.ollama.generate(
                prompt=enhanced_message,
                context_messages=context[:-1] if context else None,
                stream=True
            )
        
        # Collect chunks and yield them
        full_response = ""
        async for chunk in stream:
            full_response += chunk
            yield chunk
        
        # Add complete response to memory
        self.memory.add_message("assistant", full_response)
    
    def _extract_message(self, response: Dict, is_chat_api: bool) -> str:
        """Extract the message content from Ollama response."""
        if is_chat_api and "message" in response:
            return response["message"].get("content", "")
        elif "response" in response:
            return response["response"]
        return ""
    
    def get_history(self, limit: int = None):
        """Get conversation history."""
        return self.memory.get_history(limit=limit)
    
    def clear_history(self):
        """Clear conversation history."""
        self.memory.clear_history()
    
    async def list_models(self):
        """List available models."""
        return await self.ollama.list_models()
    
    def switch_model(self, model_name: str):
        """Switch the active model."""
        self.ollama.set_model(model_name)
        return {"model": model_name, "status": "switched"}
    
    def get_current_model(self) -> str:
        """Get the current model name."""
        return self.ollama.current_model


# Global controller instance
conversation_controller = ConversationController()
