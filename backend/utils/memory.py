"""Memory management for conversation history."""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from backend.utils.config import settings


class ConversationMemory:
    """Manages conversation history with persistent storage."""
    
    def __init__(self, memory_file: Optional[Path] = None):
        self.memory_file = memory_file or settings.memory_file
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Create memory file if it doesn't exist."""
        if not self.memory_file.exists():
            self._save_memory({
                "conversations": [],
                "metadata": {
                    "created_at": datetime.now().isoformat(),
                    "last_updated": None,
                    "total_messages": 0
                }
            })
    
    def _load_memory(self) -> Dict:
        """Load memory from file."""
        try:
            with open(self.memory_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {
                "conversations": [],
                "metadata": {
                    "created_at": datetime.now().isoformat(),
                    "last_updated": None,
                    "total_messages": 0
                }
            }
    
    def _save_memory(self, data: Dict):
        """Save memory to file."""
        data["metadata"]["last_updated"] = datetime.now().isoformat()
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def add_message(self, role: str, content: str):
        """Add a message to conversation history."""
        memory = self._load_memory()
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        
        memory["conversations"].append(message)
        memory["metadata"]["total_messages"] = len(memory["conversations"])
        
        # Trim history if it exceeds max_history
        max_messages = settings.max_history * 2  # *2 for user + assistant pairs
        if len(memory["conversations"]) > max_messages:
            memory["conversations"] = memory["conversations"][-max_messages:]
        
        self._save_memory(memory)
    
    def get_history(self, limit: Optional[int] = None) -> List[Dict]:
        """Get conversation history."""
        memory = self._load_memory()
        conversations = memory.get("conversations", [])
        
        if limit:
            return conversations[-limit:]
        return conversations
    
    def clear_history(self):
        """Clear all conversation history."""
        self._save_memory({
            "conversations": [],
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "last_updated": None,
                "total_messages": 0
            }
        })
    
    def get_context_messages(self) -> List[Dict[str, str]]:
        """Get messages formatted for Ollama API (role + content)."""
        history = self.get_history()
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in history
        ]


# Global memory instance
memory = ConversationMemory()
