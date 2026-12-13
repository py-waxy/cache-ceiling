"""Django decorator and mixin that register a view ceiling and set Cache-Control."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, ClassVar, TypeVar

from django.http import HttpRequest, HttpResponse

F = TypeVar("F", bound=Callable[..., HttpResponse])

_REGISTRY: dict[Callable[..., Any], int] = {}


def _validate_seconds(seconds: Any) -> int:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("cache_ceiling seconds must be a non-negative integer")
    if seconds < 0:
        raise ValueError("cache_ceiling seconds must be a non-negative integer")
    return seconds


def _apply_cache_control(response: HttpResponse, seconds: int) -> HttpResponse:
    if seconds == 0:
        response["Cache-Control"] = "no-store"
    else:
        response["Cache-Control"] = f"public, max-age={seconds}"
    return response


def _register_view(view: Callable[..., Any], seconds: int) -> Callable[..., Any]:
    view._cache_ceiling_seconds = seconds  # type: ignore[attr-defined]
    _REGISTRY[view] = seconds
    return view


def cache_ceiling(seconds: int) -> Callable[[F], F]:
    """Mark the longest time a shared cache may keep the response."""
    seconds = _validate_seconds(seconds)

    def decorator(view: F) -> F:
        @wraps(view)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            response = view(request, *args, **kwargs)
            return _apply_cache_control(response, seconds)

        _register_view(wrapped, seconds)
        return wrapped  # type: ignore[return-value]

    return decorator


class CacheCeilingMixin:
    """Apply a cache ceiling to a class-based view (Django or DRF).

    Set ``cache_ceiling_seconds`` on the class. ``as_view()`` registers the
    dispatched callable for export and sets Cache-Control on each response.
    """

    cache_ceiling_seconds: ClassVar[int]

    @classmethod
    def as_view(cls, **initkwargs: Any) -> Callable[..., HttpResponse]:
        if not hasattr(cls, "cache_ceiling_seconds"):
            raise TypeError(f"{cls.__name__} must define cache_ceiling_seconds")
        seconds = _validate_seconds(cls.cache_ceiling_seconds)
        view = super().as_view(**initkwargs)  # type: ignore[misc]

        @wraps(view)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            response = view(request, *args, **kwargs)
            return _apply_cache_control(response, seconds)

        _register_view(wrapped, seconds)
        return wrapped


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
