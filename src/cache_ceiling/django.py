"""Django decorator that registers a view ceiling and sets Cache-Control."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

from django.http import HttpRequest, HttpResponse

F = TypeVar("F", bound=Callable[..., HttpResponse])

_REGISTRY: dict[Callable[..., Any], int] = {}


def cache_ceiling(seconds: int) -> Callable[[F], F]:
    """Mark the longest time a shared cache may keep the response."""
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("cache_ceiling seconds must be a non-negative integer")
    if seconds < 0:
        raise ValueError("cache_ceiling seconds must be a non-negative integer")

    def decorator(view: F) -> F:
        @wraps(view)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            response = view(request, *args, **kwargs)
            if seconds == 0:
                response["Cache-Control"] = "no-store"
            else:
                response["Cache-Control"] = f"public, max-age={seconds}"
            return response

        wrapped._cache_ceiling_seconds = seconds  # type: ignore[attr-defined]
        _REGISTRY[wrapped] = seconds
        return wrapped  # type: ignore[return-value]

    return decorator


def registered_ceilings() -> dict[Callable[..., Any], int]:
    """Return a copy of the registered view -> ceiling map."""
    return dict(_REGISTRY)


def clear_registry() -> None:
    """Remove all registered ceilings. Used by tests."""
    _REGISTRY.clear()


def restore_registry(ceilings: dict[Callable[..., Any], int]) -> None:
    """Replace the registry. Used by tests."""
    _REGISTRY.clear()
    _REGISTRY.update(ceilings)
