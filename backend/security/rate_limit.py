"""Rate limiting utilities."""

from time import time

REQUEST_LOG = {}
LIMIT_PER_MINUTE = 60


def allow_request(api_key: str) -> bool:
    now = int(time())
    window = now // 60
    key = f"{api_key}:{window}"
    REQUEST_LOG.setdefault(key, 0)

    if REQUEST_LOG[key] >= LIMIT_PER_MINUTE:
        return False

    REQUEST_LOG[key] += 1
    return True
