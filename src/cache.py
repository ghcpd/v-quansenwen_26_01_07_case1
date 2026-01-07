"""
Caching layer for feature flag evaluations.

Uses in-memory cache with TTL support. For distributed systems,
consider using Redis or Memcached instead.
"""

import time
from typing import Optional, Any, Dict, Tuple


class FlagCache:
    """
    In-memory cache for feature flag evaluation results.
    
    Uses TTL-based expiration with support for manual invalidation.
    Cache keys are based on flag name and user ID for consistent results.
    """
    
    def __init__(self, default_ttl: int = 300):
        """
        Initialize cache.
        
        Args:
            default_ttl: Default time-to-live in seconds (default: 300)
        """
        self._cache: Dict[str, Tuple[Any, float]] = {}
        self._default_ttl = default_ttl
    
    def _make_key(self, flag_name: str, user_id: Optional[int]) -> str:
        """Generate cache key from flag name and user ID"""
        if user_id is not None:
            return f"{flag_name}:{user_id}"
        return flag_name
    
    def get(self, flag_name: str, user_id: Optional[int] = None) -> Optional[bool]:
        """
        Retrieve cached flag evaluation result.
        
        Returns None if not in cache or expired.
        """
        key = self._make_key(flag_name, user_id)
        
        if key not in self._cache:
            return None
        
        value, expires_at = self._cache[key]
        
        # Check if expired
        if time.time() > expires_at:
            del self._cache[key]
            return None
        
        return value
    
    def set(self, flag_name: str, user_id: Optional[int], 
            value: bool, ttl: Optional[int] = None):
        """
        Store flag evaluation result in cache.
        
        Args:
            flag_name: Name of the flag
            user_id: User ID (None for global flags)
            value: Evaluation result
            ttl: Time-to-live in seconds (uses default if not specified)
        """
        key = self._make_key(flag_name, user_id)
        ttl = ttl if ttl is not None else self._default_ttl
        expires_at = time.time() + ttl
        
        self._cache[key] = (value, expires_at)
    
    def invalidate(self, flag_name: str):
        """
        Invalidate all cache entries for a specific flag.
        
        This removes both global and user-specific cached results.
        """
        # Remove all keys starting with flag_name
        keys_to_remove = [k for k in self._cache.keys() if k.startswith(f"{flag_name}:") or k == flag_name]
        for key in keys_to_remove:
            del self._cache[key]
    
    def clear(self):
        """Clear entire cache"""
        self._cache.clear()
    
    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        total = len(self._cache)
        expired = sum(1 for _, expires_at in self._cache.values() 
                     if time.time() > expires_at)
        return {
            'total_entries': total,
            'expired_entries': expired,
            'active_entries': total - expired
        }


def warm_cache(flags: 'FeatureFlags', flag_names: list, user_ids: list = None):
    """
    Pre-populate cache with flag evaluations.
    
    Useful for warming up cache on application startup for critical flags.
    
    Args:
        flags: FeatureFlags instance
        flag_names: List of flag names to warm
        user_ids: Optional list of user IDs to pre-compute for
    """
    for flag_name in flag_names:
        if user_ids:
            for user_id in user_ids:
                # This will evaluate and cache the result
                flags.is_enabled(flag_name, user_id=user_id)
        else:
            # Cache global flag result  
            flags.is_enabled(flag_name)
