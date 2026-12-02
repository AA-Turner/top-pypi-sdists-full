import redis.asyncio as redis
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

class SovereignRedisClient:
    """
    Centralized, production-ready Redis client for the YantramOps ecosystem.
    Handles caching, fast-path resolution, cursors, and state tracking.
    """

    def __init__(self, host: Optional[str] = None, port: Optional[int] = None, password: Optional[str] = None):
        # Safely pull from settings or use robust defaults
        redis_settings = getattr(settings, "redis", None)

        self.host = host or (getattr(redis_settings, "host",
                                     None) if redis_settings else None) or "yantram-redis-service.yantram-well.svc.cluster.local"
        self.port = port or (getattr(redis_settings, "port", None) if redis_settings else None) or 6379
        self.password = password or (getattr(redis_settings, "password", None) if redis_settings else None) or None

        self.r: Optional[redis.Redis] = None
        self._connected = False

    async def connect(self) -> None:
        """Establish asynchronous connection to the Redis cluster mesh."""
        if self._connected and self.r:
            return
        
        try:
            self.r = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                decode_responses=True
            )
            await self.r.ping()
            self._connected = True
            logger.info(f"✅ [REDIS_CLIENT] Connected successfully to cluster at {self.host}:{self.port}")
        except Exception as e:
            self._connected = False
            logger.error(f"❌ [REDIS_CLIENT] Connection failed: {str(e)}")
            logger.error(f"❌ [REDIS_CLIENT] Connection failed, Redis Host:Port : {self.host}:{self.port}")
            raise

    async def close(self) -> None:
        """Gracefully close the Redis connection pool."""
        if self.r:
            await self.r.close()
            self._connected = False
            logger.info("✅ [REDIS_CLIENT] Connection closed gracefully.")

    async def get(self, key: str) -> Optional[str]:
        """Fetch string value by key."""
        if not self._connected:
            await self.connect()
        return await self.r.get(key)

    async def setex(self, key: str, time_seconds: int, value: str) -> None:
        """Set key-value pair with an expiration timeout (TTL)."""
        if not self._connected:
            await self.connect()
        await self.r.setex(key, time_seconds, value)

    async def delete(self, key: str) -> None:
        """Remove a key from the cluster."""
        if not self._connected:
            await self.connect()
        await self.r.delete(key)

    async def health_check(self) -> Dict[str, Any]:
        """Perform cluster ping and report connection metrics."""
        try:
            if not self._connected:
                await self.connect()
            ping_res = await self.r.ping()
            return {
                "status": "healthy" if ping_res else "unhealthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "host": self.host,
                "port": self.port
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": str(e)
            }

    async def clear_pattern(self, pattern: str) -> int:
        """Asynchronously flushes cluster cache entries using non-blocking wildcard matching."""
        if not self._connected:
            await self.connect()

        removed_count = 0
        try:
            # Safely iterate and delete matching keys without blocking Redis
            async for key in self.r.scan_iter(match=pattern):
                await self.r.delete(key)
                removed_count += 1

            if removed_count > 0:
                logger.info(f"🎯 [REDIS_CLIENT] Invalidated {removed_count} keys matching pattern: {pattern}")
            return removed_count
        except Exception as e:
            logger.error(f"❌ [REDIS_CLIENT] Pattern invalidation failed for '{pattern}': {e}")
            return 0