"""API routes for RAG (Retrieval-Augmented Generation) functionality."""

import os
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
from backend.services.rag import rag_service

router = APIRouter()


class QueryRequest(BaseModel):
    """Request model for RAG query."""
    query: str
    n_results: Optional[int] = 3


class DeleteDocRequest(BaseModel):
    """Request model for deleting a document."""
    filename: str


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a document (PDF or TXT).
    
    Args:
        file: Uploaded file
    
    Returns:
        Document processing result
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith(('.pdf', '.txt')):
            raise HTTPException(
                status_code=400,
                detail="Only PDF and TXT files are supported"
            )
        
        # Create uploads directory
        uploads_dir = Path("data/uploads")
        uploads_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file temporarily
        file_path = uploads_dir / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process document
        result = rag_service.add_document(
            file_path=str(file_path),
            filename=file.filename
        )
        
        # Clean up temporary file
        file_path.unlink()
        
        return result
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_documents(request: QueryRequest):
    """
    Search for relevant document chunks.
    
    Args:
        request: Query request
    
    Returns:
        List of relevant chunks
    """
    try:
        results = rag_service.search(
            query=request.query,
            n_results=request.n_results
        )
        return {
            "query": request.query,
            "results": results,
            "count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/context")
async def get_context(request: QueryRequest):
    """
    Get formatted context for a query.
    
    Args:
        request: Query request
    
    Returns:
        Formatted context string
    """
    try:
        context = rag_service.get_context_for_query(
            query=request.query,
            n_results=request.n_results
        )
        return {
            "query": request.query,
            "context": context,
            "has_context": bool(context)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def list_documents():
    """
    List all documents in the database.
    
    Returns:
        List of documents
    """
    try:
        docs = rag_service.list_documents()
        return {
            "documents": docs,
            "count": len(docs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/document")
async def delete_document(request: DeleteDocRequest):
    """
    Delete a document from the database.
    
    Args:
        request: Delete request with filename
    
    Returns:
        Deletion result
    """
    try:
        result = rag_service.delete_document(request.filename)
        if result['status'] == 'not_found':
            raise HTTPException(status_code=404, detail="Document not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/clear")
async def clear_all_documents():
    """
    Clear all documents from the database.
    
    Returns:
        Clear operation result
    """
    try:
        result = rag_service.clear_all()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats():
    """
    Get RAG database statistics.
    
    Returns:
        Database statistics
    """
    try:
        stats = rag_service.get_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
