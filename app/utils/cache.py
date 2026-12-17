import os
import time
import json
import hashlib
from typing import Any, Dict, Optional, Tuple

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None

_MEMORY_CACHE: Dict[str, Tuple[float, str]] = {}
_MAX_MEMORY_ITEMS = 256

redis_url = os.getenv("REDIS_URL")
if redis_url and redis is not None:
    cache_client = redis.Redis.from_url(
        redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
else:
    cache_client = None


def get_cache_key(prefix: str, content: str) -> str:
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return f"{prefix}:{content_hash}"


def get_cached_json(key: str) -> Optional[Any]:
    if cache_client:
        try:
            val = cache_client.get(key)
            if val:
                return json.loads(val)
        except Exception as e:
            print(f"[CACHE] Get error for {key}: {e}")

    entry = _MEMORY_CACHE.get(key)
    if entry:
        expires_at, payload = entry
        if time.time() < expires_at:
            try:
                return json.loads(payload)
            except Exception:
                _MEMORY_CACHE.pop(key, None)
        else:
            _MEMORY_CACHE.pop(key, None)
    return None


def set_cached_json(key: str, data: Any, expire_seconds: int = 86400) -> None:
    serialized = json.dumps(data)
    if cache_client:
        try:
            cache_client.setex(key, expire_seconds, serialized)
        except Exception as e:
            print(f"[CACHE] Set error for {key}: {e}")

    if len(_MEMORY_CACHE) >= _MAX_MEMORY_ITEMS:
        oldest_key = next(iter(_MEMORY_CACHE))
        _MEMORY_CACHE.pop(oldest_key, None)
    _MEMORY_CACHE[key] = (time.time() + max(1, expire_seconds), serialized)
