#!/usr/bin/env python3
"""CLI interface for the personal AI assistant."""

import asyncio
import sys
from typing import Optional
import httpx
from backend.services.ollama import ollama_service
from backend.utils.memory import memory
from backend.utils.config import settings


class AssistantCLI:
    """Command-line interface for the AI assistant."""
    
    def __init__(self):
        self.ollama = ollama_service
        self.memory = memory
        self.running = True
    
    def print_header(self):
        """Print the CLI header."""
        print("\n" + "=" * 60)
        print("   Personal AI Assistant - CLI Mode")
        print("=" * 60)
        print(f"Model: {self.ollama.current_model}")
        print(f"Ollama: {settings.ollama_host}")
        print("\nCommands:")
        print("  /help       - Show this help message")
        print("  /history    - Show conversation history")
        print("  /clear      - Clear conversation history")
        print("  /models     - List available models")
        print("  /model <name> - Switch to a different model")
        print("  /quit       - Exit the assistant")
        print("=" * 60 + "\n")
    
    def print_help(self):
        """Print help message."""
        print("\nAvailable commands:")
        print("  /help       - Show this help message")
        print("  /history    - Show conversation history")
        print("  /clear      - Clear conversation history")
        print("  /models     - List available models")
        print("  /model <name> - Switch to a different model")
        print("  /quit       - Exit the assistant")
        print()
    
    async def handle_command(self, command: str) -> bool:
        """
        Handle special commands.
        
        Returns:
            True if should continue, False if should exit
        """
        command = command.strip()
        
        if command == "/quit" or command == "/exit":
            print("\nGoodbye! 👋\n")
            return False
        
        elif command == "/help":
            self.print_help()
        
        elif command == "/history":
            history = self.memory.get_history()
            if not history:
                print("\nNo conversation history yet.\n")
            else:
                print("\n--- Conversation History ---")
                for msg in history:
                    role = msg["role"].upper()
                    content = msg["content"]
                    print(f"\n{role}: {content}")
                print("\n--- End of History ---\n")
        
        elif command == "/clear":
            self.memory.clear_history()
            print("\n✓ Conversation history cleared.\n")
        
        elif command == "/models":
            try:
                models = await self.ollama.list_models()
                print("\n--- Available Models ---")
                for model in models:
                    name = model.get("name", "Unknown")
                    current = " (current)" if name == self.ollama.current_model else ""
                    size = model.get("size", 0) / (1024**3)  # Convert to GB
                    print(f"  • {name}{current} ({size:.1f} GB)")
                print()
            except Exception as e:
                print(f"\n✗ Error listing models: {e}\n")
        
        elif command.startswith("/model "):
            model_name = command.split(" ", 1)[1].strip()
            self.ollama.set_model(model_name)
            print(f"\n✓ Switched to model: {model_name}\n")
        
        else:
            print(f"\n✗ Unknown command: {command}")
            print("Type /help for available commands.\n")
        
        return True
    
    async def chat_loop(self):
        """Main chat loop."""
        self.print_header()
        
        while self.running:
            try:
                # Get user input
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.startswith("/"):
                    self.running = await self.handle_command(user_input)
                    continue
                
                # Add user message to memory
                self.memory.add_message("user", user_input)
                
                # Get conversation context
                context = self.memory.get_context_messages()
                
                # Generate response with streaming
                print("Assistant: ", end="", flush=True)
                
                full_response = ""
                stream = await self.ollama.chat(messages=context, stream=True)
                
                async for chunk in stream:
                    print(chunk, end="", flush=True)
                    full_response += chunk
                
                print("\n")
                
                # Add assistant response to memory
                self.memory.add_message("assistant", full_response)
            
            except KeyboardInterrupt:
                print("\n\nInterrupted. Type /quit to exit.\n")
            
            except Exception as e:
                print(f"\n✗ Error: {e}\n")
    
    async def run(self):
        """Run the CLI assistant."""
        try:
            await self.chat_loop()
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋\n")


async def main():
    """Main entry point."""
    # Check if Ollama is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{settings.ollama_host}/api/tags", timeout=5.0)
            response.raise_for_status()
    except Exception as e:
        print(f"""
✗ Error: Cannot connect to Ollama at {settings.ollama_host}

Please make sure Ollama is running:
  1. Start Ollama: ollama serve
  2. Pull a model: ollama pull {settings.default_model}
  3. Run this script again

Error details: {e}
""")
        sys.exit(1)
    
    # Run the assistant
    assistant = AssistantCLI()
    await assistant.run()


if __name__ == "__main__":
    asyncio.run(main())
