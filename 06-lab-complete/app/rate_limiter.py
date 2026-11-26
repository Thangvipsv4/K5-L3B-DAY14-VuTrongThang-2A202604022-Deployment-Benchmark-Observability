"""Redis-backed sliding-window rate limiting."""
import hashlib
import time
import uuid

from fastapi import HTTPException

from app.config import settings
from app.redis_client import r

WINDOW_SECONDS = 60
_CHECK_AND_RECORD = """
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
local count = redis.call('ZCARD', KEYS[1])
if count >= limit then
    local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
    local retry_after = window
    if #oldest > 0 then
        retry_after = math.max(1, math.ceil(window - (now - tonumber(oldest[2]))))
    end
    return {0, retry_after}
end
redis.call('ZADD', KEYS[1], now, ARGV[4])
redis.call('EXPIRE', KEYS[1], window)
return {1, 0}
"""


def check_rate_limit(key: str) -> None:
    key_hash = hashlib.sha256(key.encode("utf-8")).hexdigest()
    now = time.time()
    allowed, retry_after = r.eval(
        _CHECK_AND_RECORD,
        1,
        f"rate-limit:{key_hash}",
        now,
        WINDOW_SECONDS,
        settings.rate_limit_per_minute,
        uuid.uuid4().hex,
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )
