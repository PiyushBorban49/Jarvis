"""
Redis caching service
"""
import redis
import json
import os
from typing import Any, Optional
from utils.logging_config import logger
from utils.error_handling import safe_execute

class CacheService:
    def __init__(self):
        self.in_memory_cache = {}
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        try:
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            self.redis_client.ping()
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Falling back to in-memory cache.")
            self.redis_client = None
    
    @safe_execute(default_return=None)
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if self.redis_client:
            value = self.redis_client.get(key)
            if value:
                try:
                    return json.loads(value)
                except:
                    return value
        else:
            return self.in_memory_cache.get(key)
        return None
    
    @safe_execute(default_return=False)
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL (seconds)"""
        try:
            if self.redis_client:
                if isinstance(value, (dict, list)):
                    value = json.dumps(value)
                self.redis_client.setex(key, ttl, value)
            else:
                self.in_memory_cache[key] = value
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    @safe_execute(default_return=False)
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if self.redis_client:
            self.redis_client.delete(key)
        else:
            self.in_memory_cache.pop(key, None)
        return True
    
    @safe_execute(default_return=False)
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        if self.redis_client:
            return self.redis_client.exists(key) > 0
        else:
            return key in self.in_memory_cache
    
    def cache_response(self, query: str, response: str, ttl: int = 1800):
        """Cache query response"""
        cache_key = f"query:{hash(query)}"
        self.set(cache_key, {"query": query, "response": response}, ttl)
    
    def get_cached_response(self, query: str) -> Optional[str]:
        """Get cached response for query"""
        cache_key = f"query:{hash(query)}"
        cached = self.get(cache_key)
        if cached:
            logger.info(f"Cache hit for query: {query[:50]}...")
            return cached.get("response")
        return None

# Singleton
cache_service = CacheService()
