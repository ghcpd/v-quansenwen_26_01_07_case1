"""
Storage layer for feature flag configurations.

Currently supports JSON file storage. Database support coming soon.
"""

import json
import os
from typing import Optional, Dict, List, Any


class FlagStorage:
    """
    Handles persistence and retrieval of feature flag configurations.
    
    Supports JSON file format with optional hot-reloading.
    """
    
    def __init__(self, filepath: str, auto_reload: bool = False):
        """
        Initialize storage with a file path.
        
        Args:
            filepath: Path to JSON configuration file
            auto_reload: If True, checks for file changes on each read (default: False)
        """
        self.filepath = filepath
        self.auto_reload = auto_reload
        self._cache = None
        self._last_modified = None
        self._load_flags()
    
    def _load_flags(self):
        """Load flags from file into memory"""
        if not os.path.exists(self.filepath):
            self._cache = {}
            return
        
        try:
            with open(self.filepath, 'r') as f:
                data = json.load(f)
                # Support both top-level and nested format
                if 'flags' in data:
                    self._cache = data['flags']
                else:
                    self._cache = data
                self._last_modified = os.path.getmtime(self.filepath)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading flags: {e}")
            self._cache = {}
    
    def _maybe_reload(self):
        """Check if file has changed and reload if necessary"""
        if not self.auto_reload:
            return
        
        if os.path.exists(self.filepath):
            current_mtime = os.path.getmtime(self.filepath)
            if current_mtime != self._last_modified:
                self._load_flags()
    
    def get_flag(self, flag_name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a flag configuration by name.
        
        Returns None if flag doesn't exist or is archived.
        """
        self._maybe_reload()
        
        if flag_name not in self._cache:
            return None
        
        flag = self._cache[flag_name]
        
        # Don't return archived flags
        if flag.get('status') == 'archived':
            return None
        
        return flag
    
    def list_all_flags(self) -> List[str]:
        """Return list of all flag names"""
        self._maybe_reload()
        return list(self._cache.keys())
    
    def save_flag(self, flag_name: str, config: Dict[str, Any]):
        """
        Save or update a flag configuration.
        
        Note: This writes immediately to disk.
        """
        self._cache[flag_name] = config
        self._write_to_file()
    
    def delete_flag(self, flag_name: str) -> bool:
        """Delete a flag from storage"""
        if flag_name in self._cache:
            del self._cache[flag_name]
            self._write_to_file()
            return True
        return False
    
    def _write_to_file(self):
        """Write current cache to file"""
        try:
            with open(self.filepath, 'w') as f:
                json.dump({'flags': self._cache}, f, indent=2)
            self._last_modified = os.path.getmtime(self.filepath)
        except IOError as e:
            print(f"Error writing flags: {e}")


class DatabaseStorage:
    """
    Database storage adapter (not yet implemented).
    
    Future implementation will support PostgreSQL, MySQL, and MongoDB.
    """
    
    def __init__(self, connection_string: str):
        raise NotImplementedError("Database storage not yet available")
