"""Configuration management using environment variables."""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project root directory
ROOT_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Ollama settings
    ollama_host: str = "http://localhost:11434"
    default_model: str = "llama2"
    temperature: float = 0.7
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Memory settings
    max_history: int = 20
    memory_file: Path = ROOT_DIR / "data" / "memory.json"
    
    # System prompt
    system_prompt_file: Path = ROOT_DIR / "config" / "system_prompt.txt"
    
    # Add ROOT_DIR as a property for global access
    ROOT_DIR: Path = ROOT_DIR
    
    class Config:
        env_prefix = ""
        case_sensitive = False
        env_file = ROOT_DIR / ".env"


# Global settings instance
settings = Settings()


def load_system_prompt() -> str:
    """Load the system prompt from file."""
    try:
        with open(settings.system_prompt_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "You are a helpful AI assistant."


def get_ollama_url(endpoint: str = "") -> str:
    """Get the full Ollama API URL."""
    base = settings.ollama_host.rstrip("/")
    if endpoint:
        return f"{base}/{endpoint.lstrip('/')}"
    return base
