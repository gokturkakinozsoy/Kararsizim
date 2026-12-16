from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse


def get_client_ip(request) -> str:
    """Extract client IP from X-Forwarded-For (set by Vercel/proxy) or REMOTE_ADDR."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(scope: str, identifier: str, limit: int, window_seconds: int) -> bool:
    """Increment sliding-window counter in Django cache and return True if limit exceeded."""
    if not getattr(settings, "RATELIMIT_ENABLED", True):
        return False

    cache_key = f"rl:{scope}:{identifier}"
    added = cache.add(cache_key, 1, timeout=window_seconds)
    if added:
        return False

    try:
        current = cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, timeout=window_seconds)
        return False

    return current > limit


def _wants_json(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def rate_limit(scope: str, limit: int, window_seconds: int, methods=("POST",), by_user: bool = False):
    """Decorator to throttle high-risk endpoints using Django's cache backend."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.method in methods:
                if by_user and request.user.is_authenticated:
                    identifier = f"user:{request.user.pk}"
                else:
                    identifier = f"ip:{get_client_ip(request)}"

                if is_rate_limited(scope, identifier, limit, window_seconds):
                    message = "Çok fazla istek gönderdiniz. Lütfen biraz bekleyip tekrar deneyin."
                    if _wants_json(request):
                        return JsonResponse({"error": message}, status=429)
                    return HttpResponse(message, status=429)

            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator
