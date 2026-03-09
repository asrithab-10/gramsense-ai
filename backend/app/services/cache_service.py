"""Simple cache service for MVP."""

import logging
from typing import Optional, Any
import json

logger = logging.getLogger(__name__)


class CacheService:
    """Simple in-memory cache for MVP. Production should use Redis."""
    
    def __init__(self):
        self._cache = {}
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        return self._cache.get(key)
    
    async def set(self, key: str, value: Any, ttl: int = 3600):
        """Set value in cache with TTL (ignored in MVP)."""
        self._cache[key] = value
    
    def clear(self):
        """Clear all cache."""
        self._cache.clear()


# Singleton instance
_cache_service = None


def get_cache_service():
    """Get or create cache service instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service
