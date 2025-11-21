"""API routes for chat functionality."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
from backend.controllers.conversation import conversation_controller

router = APIRouter()


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str
    stream: Optional[bool] = False
    use_chat_api: Optional[bool] = True


class ModelRequest(BaseModel):
    """Request model for switching models."""
    model: str


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Send a message to the AI assistant.
    
    Args:
        request: Chat request with message and options
    
    Returns:
        Assistant's response
    """
    try:
        if request.stream:
            async def generate():
                async for chunk in conversation_controller.process_message_stream(
                    request.message,
                    use_chat_api=False  # Use generate API for compatibility
                ):
                    yield chunk
            
            return StreamingResponse(generate(), media_type="text/plain")
        else:
            response = await conversation_controller.process_message(
                request.message,
                stream=False,
                use_chat_api=False  # Use generate API for compatibility
            )
            return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Send a message and stream the response.
    
    Args:
        request: Chat request with message
    
    Returns:
        Streaming response
    """
    try:
        async def generate():
            async for chunk in conversation_controller.process_message_stream(
                request.message,
                use_chat_api=False  # Use generate API for compatibility
            ):
                yield chunk
        
        return StreamingResponse(generate(), media_type="text/plain")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_history(limit: Optional[int] = None):
    """
    Get conversation history.
    
    Args:
        limit: Maximum number of messages to return
    
    Returns:
        List of conversation messages
    """
    try:
        history = conversation_controller.get_history(limit=limit)
        return {"history": history, "count": len(history)}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history")
async def clear_history():
    """
    Clear conversation history.
    
    Returns:
        Success message
    """
    try:
        conversation_controller.clear_history()
        return {"status": "success", "message": "History cleared"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def list_models():
    """
    List available Ollama models.
    
    Returns:
        List of available models
    """
    try:
        models = await conversation_controller.list_models()
        current_model = conversation_controller.get_current_model()
        return {
            "models": models,
            "current_model": current_model
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/model")
async def switch_model(request: ModelRequest):
    """
    Switch the active model.
    
    Args:
        request: Model request with model name
    
    Returns:
        Success message with new model name
    """
    try:
        result = conversation_controller.switch_model(request.model)
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_status():
    """
    Get system status.
    
    Returns:
        System status information
    """
    try:
        return {
            "status": "online",
            "current_model": conversation_controller.get_current_model(),
            "message_count": len(conversation_controller.get_history())
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
