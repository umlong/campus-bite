from datetime import datetime, timedelta
from typing import Any, Optional, Dict
import hashlib
import json


class SimpleCache:
    """In-memory cache for meal windows and recommendations."""

    def __init__(self, ttl_seconds: int = 300):
        self.cache: Dict[str, tuple[Any, datetime]] = {}
        self.ttl = ttl_seconds

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired."""
        if key not in self.cache:
            return None

        value, expiry = self.cache[key]
        if datetime.utcnow() > expiry:
            del self.cache[key]
            return None

        return value

    def set(self, key: str, value: Any) -> None:
        """Set value in cache with TTL."""
        expiry = datetime.utcnow() + timedelta(seconds=self.ttl)
        self.cache[key] = (value, expiry)

    def invalidate(self, key: str) -> None:
        """Remove key from cache."""
        if key in self.cache:
            del self.cache[key]

    def invalidate_pattern(self, pattern: str) -> None:
        """Remove all keys matching pattern (simple substring match)."""
        keys_to_delete = [k for k in self.cache.keys() if pattern in k]
        for key in keys_to_delete:
            del self.cache[key]

    def clear(self) -> None:
        """Clear all cache."""
        self.cache.clear()


# Global cache instance
_cache = SimpleCache(ttl_seconds=300)  # 5 minute TTL


def get_cache() -> SimpleCache:
    """Get global cache instance."""
    return _cache


def cache_key(user_id: int, resource: str, params: Optional[dict] = None) -> str:
    """Generate cache key from user_id, resource, and params."""
    key_parts = f"{user_id}:{resource}"
    if params:
        param_str = json.dumps(params, sort_keys=True)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
        key_parts += f":{param_hash}"
    return key_parts
