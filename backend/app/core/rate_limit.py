from collections import defaultdict, deque
import threading
import time

from app.core.config import get_settings
from app.core.exceptions import AppError


class SlidingWindowRateLimiter:
    """In-memory sliding window rate limiter for login attempts by client key."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        settings = get_settings()
        max_req = settings.login_rate_limit_max
        window = settings.login_rate_limit_window_seconds
        now = time.monotonic()
        cutoff = now - window

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_req:
                raise AppError(
                    status_code=429,
                    codigo="LIMITE_REQUISICOES",
                    mensagem="Muitas tentativas de login a partir desta origem. Aguarde um momento e tente novamente.",
                    detalhes={"retry_after_seconds": window},
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


login_rate_limiter = SlidingWindowRateLimiter()
