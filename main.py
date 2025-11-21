"""Main server entry point."""

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from backend.routes import chat, rag
from backend.utils.config import settings

# Initialize FastAPI app
app = FastAPI(
    title="Personal AI Assistant",
    description="Local AI assistant powered by Ollama with RAG capabilities",
    version="2.0.0"
)

# Include routers
app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(rag.router, prefix="/api/rag", tags=["rag"])

# Serve static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)

try:
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
except RuntimeError:
    pass  # Static files already mounted or directory doesn't exist


@app.get("/")
async def root():
    """Serve the web UI."""
    index_path = static_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {
        "message": "Personal AI Assistant API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "personal-ai-assistant"}


def main():
    """Run the server."""
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║        Personal AI Assistant - Powered by Ollama         ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝

Server starting...
- API Server: http://{settings.host}:{settings.port}
- Web UI:     http://localhost:{settings.port}
- API Docs:   http://localhost:{settings.port}/docs
- Model:      {settings.default_model}

Press CTRL+C to stop
""")
    
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
