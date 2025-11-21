"""RAG (Retrieval-Augmented Generation) service using ChromaDB."""

import os
from pathlib import Path
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from PyPDF2 import PdfReader
from backend.utils.config import settings


class RAGService:
    """Service for document management and retrieval using ChromaDB."""
    
    def __init__(self):
        # Initialize ChromaDB client
        self.data_dir = Path(settings.ROOT_DIR) / "data" / "chromadb"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.client = chromadb.PersistentClient(
            path=str(self.data_dir),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        print(f"✓ RAG Service initialized with {self.collection.count()} documents")
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")
    
    def extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from plain text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception as e:
            raise ValueError(f"Error reading text file: {str(e)}")
    
    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:
                chunks.append(chunk)
        
        return chunks
    
    def add_document(
        self,
        file_path: str,
        filename: str,
        chunk_size: int = 500
    ) -> Dict:
        """
        Add a document to the vector database.
        
        Args:
            file_path: Path to the document file
            filename: Name of the file
            chunk_size: Size of text chunks
        
        Returns:
            Dict with document information
        """
        # Extract text based on file type
        if filename.lower().endswith('.pdf'):
            text = self.extract_text_from_pdf(file_path)
        elif filename.lower().endswith('.txt'):
            text = self.extract_text_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {filename}")
        
        # Split into chunks
        chunks = self.chunk_text(text, chunk_size)
        
        # Generate unique IDs for chunks
        doc_id = filename.replace('.', '_').replace(' ', '_')
        chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        
        # Add to ChromaDB
        self.collection.add(
            documents=chunks,
            ids=chunk_ids,
            metadatas=[
                {
                    "filename": filename,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                }
                for i in range(len(chunks))
            ]
        )
        
        return {
            "filename": filename,
            "chunks": len(chunks),
            "characters": len(text),
            "status": "success"
        }
    
    def search(
        self,
        query: str,
        n_results: int = 5
    ) -> List[Dict]:
        """
        Search for relevant document chunks.
        
        Args:
            query: Search query
            n_results: Number of results to return
        
        Returns:
            List of relevant chunks with metadata
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        if not results['documents'][0]:
            return []
        
        # Format results
        formatted_results = []
        for i, doc in enumerate(results['documents'][0]):
            formatted_results.append({
                "text": doc,
                "metadata": results['metadatas'][0][i],
                "distance": results['distances'][0][i] if 'distances' in results else None
            })
        
        return formatted_results
    
    def get_context_for_query(
        self,
        query: str,
        n_results: int = 3
    ) -> str:
        """
        Get formatted context for a query to inject into prompts.
        
        Args:
            query: User's query
            n_results: Number of context chunks
        
        Returns:
            Formatted context string
        """
        results = self.search(query, n_results)
        
        if not results:
            return ""
        
        context_parts = ["Retrieved Context:\n"]
        for i, result in enumerate(results, 1):
            filename = result['metadata']['filename']
            text = result['text']
            context_parts.append(f"[Source: {filename}]\n{text}\n")
        
        return "\n".join(context_parts)
    
    def list_documents(self) -> List[Dict]:
        """List all documents in the database."""
        # Get all unique filenames
        all_data = self.collection.get()
        
        if not all_data['metadatas']:
            return []
        
        # Group by filename
        doc_map = {}
        for metadata in all_data['metadatas']:
            filename = metadata['filename']
            if filename not in doc_map:
                doc_map[filename] = {
                    "filename": filename,
                    "chunks": 0
                }
            doc_map[filename]['chunks'] += 1
        
        return list(doc_map.values())
    
    def delete_document(self, filename: str) -> Dict:
        """Delete all chunks of a document."""
        doc_id = filename.replace('.', '_').replace(' ', '_')
        
        # Get all IDs for this document
        all_data = self.collection.get()
        ids_to_delete = [
            all_data['ids'][i]
            for i, meta in enumerate(all_data['metadatas'])
            if meta['filename'] == filename
        ]
        
        if ids_to_delete:
            self.collection.delete(ids=ids_to_delete)
            return {
                "filename": filename,
                "deleted_chunks": len(ids_to_delete),
                "status": "success"
            }
        else:
            return {
                "filename": filename,
                "status": "not_found"
            }
    
    def clear_all(self) -> Dict:
        """Clear all documents from the database."""
        count = self.collection.count()
        self.client.delete_collection("documents")
        self.collection = self.client.create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        return {
            "deleted_count": count,
            "status": "success"
        }
    
    def get_stats(self) -> Dict:
        """Get database statistics."""
        docs = self.list_documents()
        return {
            "total_documents": len(docs),
            "total_chunks": self.collection.count(),
            "documents": docs
        }


# Global RAG service instance
rag_service = RAGService()
