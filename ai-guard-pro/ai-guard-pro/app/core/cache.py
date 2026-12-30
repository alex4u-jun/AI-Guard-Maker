"""
AI Guard Pro - TTL in-memory cache
Removes the inefficiency of loading rules/thresholds from the DB on every request
Default TTL is 5 minutes - invalidate_tenant_cache() must be called when rules change
"""
import time
import logging
from typing import Any, Optional
from threading import Lock

logger = logging.getLogger(__name__)


class TTLCache:
    """Thread-safe TTL cache"""

    def __init__(self):
        self._store: dict = {}  # { key: (value, expire_at) }
        self._lock  = Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            item = self._store.get(key)
            if not item:
                return None
            value, expire_at = item
            if time.monotonic() > expire_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: int = 300):
        with self._lock:
            self._store[key] = (value, time.monotonic() + ttl)

    def delete(self, key: str):
        with self._lock:
            self._store.pop(key, None)

    def delete_prefix(self, prefix: str):
        """Delete all keys starting with prefix (tenant cache invalidation)"""
        with self._lock:
            keys = [k for k in self._store if k.startswith(prefix)]
            for k in keys:
                del self._store[k]
            if keys:
                logger.info(f"[cache] {len(keys)}개 무효화: {prefix}*")


# ── Singleton cache instances ──────────────────────────────────
cache = TTLCache()


# ── Cache keys ──────────────────────────────────────────────
def cache_key_thresholds(tenant_id: str)    -> str: return f"thresholds:{tenant_id}"
def cache_key_rules(tenant_id: str)         -> str: return f"rules:{tenant_id}"
def cache_key_ai_guard_rules(tenant_id: str)-> str: return f"ai_guard_rules:{tenant_id}"
def cache_key_model_config(tenant_id: str)  -> str: return f"model_config:{tenant_id}"
def cache_key_guardrail_rules(tenant_id: str) -> str: return f"guardrail_rules:{tenant_id}"
def cache_key_keywords(tenant_id: str)        -> str: return f"keywords:{tenant_id}"


def invalidate_tenant_cache(tenant_id: str):
    """Invalidate the entire tenant cache — called when rules are changed in the admin"""
    for prefix in ["thresholds:", "rules:", "ai_guard_rules:", "model_config:",
                   "guardrail_rules:", "keywords:"]:
        cache.delete_prefix(f"{prefix}{tenant_id}")