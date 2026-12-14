import os

import redis
from fastapi import HTTPException, Request

from flowscript.security import (
    is_playground_mode,
    PLAYGROUND_RATE_LIMIT_WINDOW,
)

redis_client = redis.Redis.from_url(
    os.environ["REDIS_URL"],
    socket_connect_timeout=3,
    socket_timeout=3,
)

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

return {count, redis.call('TTL', KEYS[1])}
"""

def enforce_rate_limit(
    request: Request,
    action: str,
    limit: int,
):
    if not is_playground_mode():
        return

    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    key = f"taskkernel:rate_limit:{action}:{client_ip}"

    try:
        count, ttl = redis_client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            PLAYGROUND_RATE_LIMIT_WINDOW,
        )

    except redis.RedisError as e:
        raise HTTPException(
            status_code=503,
            detail="Rate limiting service unavailable.",
        ) from e

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Try again later.",
            headers={
                "Retry-After": str(max(1, ttl))
            },
        )