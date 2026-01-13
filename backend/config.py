"""
Configuration management for Lucas application
Loads settings from config.yaml with fallback to defaults
"""

from pathlib import Path
from typing import Any
import sys

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class Config:
    """Application configuration manager"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self._config = self._defaults()
        self.load()
    
    def load(self):
        """Load configuration from YAML file"""
        if not YAML_AVAILABLE:
            return
            
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = yaml.safe_load(f)
                    if loaded_config:
                        self._merge_config(loaded_config)
            except Exception as e:
                # Use stderr instead of logger to avoid circular import (config loads before logger)
                sys.stderr.write(f"Config warning: Failed to load {self.config_path}: {e}\n")
    
    def _merge_config(self, loaded_config: dict):
        """Merge loaded config with defaults"""
        for key, value in loaded_config.items():
            if key in self._config and isinstance(value, dict):
                self._config[key].update(value)
            else:
                self._config[key] = value
    
    def _defaults(self) -> dict:
        """Default configuration values"""
        return {
            'scan': {
                'tolerance': 0.5,
                'output_folder': 'User Match'
            },
            'server': {
                'host': '0.0.0.0',
                'port': 8000
            },
            'ui': {
                'theme': 'dark',
                'window_width': 960,
                'window_height': 600
            }
        }
    
    def get(self, *keys) -> Any:
        """
        Get configuration value by key path
        
        Example:
            config.get('scan', 'tolerance') -> 0.5
        """
        value = self._config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None
        return value


# Global configuration instance
config = Config()
