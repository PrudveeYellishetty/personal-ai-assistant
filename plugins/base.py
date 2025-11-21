"""Base plugin architecture for extensibility."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class Plugin(ABC):
    """Base class for all plugins."""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self.enabled = True
    
    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the plugin's main functionality.
        
        Args:
            context: Execution context with user message, history, etc.
        
        Returns:
            Result dict with plugin output
        """
        pass
    
    def enable(self):
        """Enable the plugin."""
        self.enabled = True
    
    def disable(self):
        """Disable the plugin."""
        self.enabled = False
    
    def get_info(self) -> Dict[str, str]:
        """Get plugin information."""
        return {
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled
        }


class PluginManager:
    """Manages plugin lifecycle and execution."""
    
    def __init__(self):
        self.plugins: Dict[str, Plugin] = {}
    
    def register(self, plugin: Plugin):
        """Register a new plugin."""
        self.plugins[plugin.name] = plugin
    
    def unregister(self, plugin_name: str):
        """Unregister a plugin."""
        if plugin_name in self.plugins:
            del self.plugins[plugin_name]
    
    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """Get a plugin by name."""
        return self.plugins.get(plugin_name)
    
    def list_plugins(self) -> list[Dict[str, str]]:
        """List all registered plugins."""
        return [plugin.get_info() for plugin in self.plugins.values()]
    
    async def execute_plugin(
        self,
        plugin_name: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a specific plugin."""
        plugin = self.get_plugin(plugin_name)
        
        if not plugin:
            raise ValueError(f"Plugin '{plugin_name}' not found")
        
        if not plugin.enabled:
            raise ValueError(f"Plugin '{plugin_name}' is disabled")
        
        return await plugin.execute(context)


# Global plugin manager
plugin_manager = PluginManager()


# Example plugin implementation
class GreetingPlugin(Plugin):
    """Example plugin that adds greeting functionality."""
    
    def __init__(self):
        super().__init__(
            name="greeting",
            description="Adds personalized greeting to responses"
        )
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Add a greeting based on time of day."""
        from datetime import datetime
        
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            greeting = "Good morning"
        elif 12 <= hour < 17:
            greeting = "Good afternoon"
        elif 17 <= hour < 22:
            greeting = "Good evening"
        else:
            greeting = "Hello"
        
        return {
            "greeting": greeting,
            "timestamp": datetime.now().isoformat()
        }


# Register example plugin
plugin_manager.register(GreetingPlugin())
