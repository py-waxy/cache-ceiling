"""Export registered Django view ceilings to an API manifest."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from django.urls import URLPattern, URLResolver, get_resolver

from cache_ceiling.django import registered_ceilings

_CONVERTER = re.compile(r"<(?:(?P<converter>[^>:]+):)?(?P<name>[^>]+)>")


class ExportError(Exception):
    """Raised when a registered view cannot be exported."""


def export_manifest() -> dict[str, Any]:
    """Build the API manifest from decorated views in the current URLconf."""
    ceilings = registered_ceilings()
    path_by_view = _paths_by_view(get_resolver())
    routes: list[dict[str, Any]] = []
    for view, seconds in ceilings.items():
        if view not in path_by_view:
            name = getattr(view, "__name__", repr(view))
            raise ExportError(f"registered view has no route: {name}")
        routes.append({"path": path_by_view[view], "ceiling_seconds": seconds})
    routes.sort(key=lambda route: route["path"])
    return {"routes": routes}


def write_manifest(output: str | Path) -> dict[str, Any]:
    """Write the API manifest to a JSON file and return it."""
    manifest = export_manifest()
    path = Path(output)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _paths_by_view(
    resolver: URLResolver,
    prefix: str = "",
) -> dict[Callable[..., Any], str]:
    mapping: dict[Callable[..., Any], str] = {}
    for pattern in resolver.url_patterns:
        if isinstance(pattern, URLResolver):
            mapping.update(_paths_by_view(pattern, prefix + _route_text(pattern)))
            continue
        if not isinstance(pattern, URLPattern):
            continue
        callback = pattern.callback
        route = _normalize_route(prefix + _route_text(pattern))
        mapping[callback] = route
    return mapping


def _route_text(pattern: URLPattern | URLResolver) -> str:
    route = str(pattern.pattern)
    return route


def _normalize_route(route: str) -> str:
    path = _CONVERTER.sub(r"{\g<name>}", route)
    if not path.startswith("/"):
        path = "/" + path
    return path
