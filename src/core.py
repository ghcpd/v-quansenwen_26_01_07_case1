"""
Core feature flag evaluation engine.

This module provides the main interface for feature flag evaluation.
It coordinates between storage, caching, and rule evaluation layers.
"""

import hashlib
import json
from typing import Optional, Dict, Any
from .storage import FlagStorage
from .cache import FlagCache
from .rules import evaluate_rule
from .validators import validate_context


class FeatureFlags:
    """
    Main feature flag evaluation class.
    
    Supports multiple evaluation strategies and caching.
    Use from_file() class method to initialize from JSON configuration.
    """
    
    def __init__(self, storage: FlagStorage, use_cache: bool = True):
        self.storage = storage
        self.cache = FlagCache() if use_cache else None
        self._default_ttl = 300
    
    @classmethod
    def from_file(cls, filepath: str):
        """Load flags from JSON configuration file"""
        storage = FlagStorage(filepath)
        return cls(storage)
    
    def is_enabled(self, flag_name: str, user_id: Optional[int] = None, 
                   context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Check if a feature flag is enabled for the given context.
        
        Args:
            flag_name: Name of the feature flag
            user_id: User ID for percentage-based rollouts (legacy)
            context: Additional context including user_groups for segment targeting
            
        Returns:
            True if feature is enabled, False otherwise
            
        Note: For missing flags, returns False as safe default.
        For disabled flags, always returns False.
        """
        # Check cache first
        if self.cache:
            cached = self.cache.get(flag_name, user_id)
            if cached is not None:
                return cached
        
        # Load flag configuration
        flag_config = self.storage.get_flag(flag_name)
        if not flag_config:
            return False
        
        # Check if flag is disabled
        if not flag_config.get('enabled', False):
            return False
        
        # Validate context
        if context:
            validate_context(context)
        
        # Evaluate based on strategy
        strategy = flag_config.get('strategy', 'boolean')
        result = self._evaluate_flag(flag_config, strategy, user_id, context)
        
        # Cache result
        if self.cache:
            self.cache.set(flag_name, user_id, result, ttl=self._default_ttl)
        
        return result
    
    def _evaluate_flag(self, config: Dict, strategy: str, 
                      user_id: Optional[int], context: Optional[Dict]) -> bool:
        """Evaluate flag based on strategy"""
        if strategy == 'boolean':
            return True
        
        elif strategy == 'percentage':
            if user_id is None:
                return False
            
            # Use percentage from config
            percentage = config.get('percentage', config.get('rollout', 0))
            
            # Hash user_id for consistent bucketing
            hash_val = int(hashlib.md5(str(user_id).encode()).hexdigest(), 16)
            bucket = hash_val % 100
            
            return bucket < percentage
        
        elif strategy == 'segment':
            # Use new segment targeting
            if not context or 'user_groups' not in context:
                return False
            
            target_segments = config.get('target_segments', [])
            user_groups = context['user_groups']
            
            # Check if any user group matches target segments
            return any(group in target_segments for group in user_groups)
        
        elif strategy == 'rule':
            return evaluate_rule(config.get('rule', {}), context or {})
        
        return False
    
    def get_flag_config(self, flag_name: str) -> Optional[Dict]:
        """Get the full configuration for a flag"""
        return self.storage.get_flag(flag_name)
    
    def list_flags(self):
        """List all available flags"""
        return self.storage.list_all_flags()
    
    def invalidate_cache(self, flag_name: Optional[str] = None):
        """Invalidate cache for a specific flag or all flags"""
        if self.cache:
            if flag_name:
                self.cache.invalidate(flag_name)
            else:
                self.cache.clear()
