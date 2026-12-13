"""Discover API cache ceilings from live Cache-Control headers."""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

_MAX_AGE = re.compile(r"(?:^|[,;\s])max-age\s*=\s*(?P<seconds>\d+)", re.I)
_PARAM = re.compile(r"\{([^}]+)\}")
_CONVERTER = re.compile(r"<(?:(?P<converter>[^>:]+):)?(?P<name>[^>]+)>")


class DiscoverError(Exception):
    """Raised when discover cannot build a manifest."""


@dataclass(frozen=True)
class ProbeResult:
    path: str
    ceiling_seconds: int | None
    detail: str


def parse_cache_control(header: str | None) -> int | None:
    """Return ceiling seconds from a Cache-Control header, or None if unknown."""
    if header is None or not header.strip():
        return None
    lowered = header.lower()
    if "no-store" in lowered:
        return 0
    match = _MAX_AGE.search(header)
    if match:
        return int(match.group("seconds"))
    return None


def concrete_probe_path(route: str) -> str:
    """Replace {param} placeholders with simple sample values for probing."""

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in {"pk", "id"} or name.endswith("_id"):
            return "1"
        if name in {"int", "page"}:
            return "1"
        return "sample"

    path = _PARAM.sub(repl, route)
    if not path.startswith("/"):
        path = "/" + path
    return path


def load_paths_file(path: str | Path) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    routes: list[str] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("/"):
            line = "/" + line
        routes.append(line)
    if not routes:
        raise DiscoverError(f"paths file has no routes: {path}")
    return routes


def list_urlconf_routes() -> list[str]:
    """Return normalized routes from the current Django URLconf."""
    try:
        from django.urls import URLPattern, URLResolver, get_resolver
    except ImportError as exc:
        raise DiscoverError("Django is required for --urlconf") from exc

    routes: list[str] = []

    def walk(resolver: Any, prefix: str = "") -> None:
        for pattern in resolver.url_patterns:
            if isinstance(pattern, URLResolver):
                walk(pattern, prefix + str(pattern.pattern))
                continue
            if not isinstance(pattern, URLPattern):
                continue
            route = _normalize_route(prefix + str(pattern.pattern))
            routes.append(route)

    walk(get_resolver())
    # Stable unique order
    return sorted(set(routes))


def probe_route(
    base_url: str,
    route: str,
    *,
    timeout: float = 10.0,
) -> ProbeResult:
    """GET the route and parse Cache-Control into a ceiling."""
    probe = concrete_probe_path(route)
    url = urljoin(base_url.rstrip("/") + "/", probe.lstrip("/"))
    request = urllib.request.Request(url, method="GET")
    opener = urllib.request.build_opener(_NoRedirectHandler)
    try:
        with opener.open(request, timeout=timeout) as response:
            header = response.headers.get("Cache-Control")
            ceiling = parse_cache_control(header)
            if ceiling is None:
                detail = f"no usable Cache-Control on {url} (got {header!r})"
            else:
                detail = f"{url} Cache-Control={header!r}"
            return ProbeResult(path=route, ceiling_seconds=ceiling, detail=detail)
    except urllib.error.HTTPError as exc:
        header = exc.headers.get("Cache-Control") if exc.headers else None
        ceiling = parse_cache_control(header)
        if ceiling is not None:
            return ProbeResult(
                path=route,
                ceiling_seconds=ceiling,
                detail=f"{url} HTTP {exc.code} Cache-Control={header!r}",
            )
        return ProbeResult(
            path=route,
            ceiling_seconds=None,
            detail=f"{url} HTTP {exc.code}",
        )
    except urllib.error.URLError as exc:
        return ProbeResult(path=route, ceiling_seconds=None, detail=f"{url} {exc}")


def discover_routes(
    base_url: str,
    routes: list[str],
    *,
    strict: bool = False,
) -> dict[str, Any]:
    """Probe routes and build an API manifest."""
    found: list[dict[str, Any]] = []
    errors: list[str] = []
    for route in routes:
        result = probe_route(base_url, route)
        if result.ceiling_seconds is None:
            message = f"skip {route}: {result.detail}"
            if strict:
                errors.append(message)
            else:
                print(f"cache-ceiling: {message}", file=sys.stderr)
            continue
        found.append({"path": route, "ceiling_seconds": result.ceiling_seconds})
    if strict and errors:
        raise DiscoverError("; ".join(errors))
    if not found:
        raise DiscoverError("no routes produced a usable Cache-Control ceiling")
    found.sort(key=lambda row: row["path"])
    return {"routes": found}


def write_discovered_manifest(output: str | Path, manifest: dict[str, Any]) -> None:
    path = Path(output)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _normalize_route(route: str) -> str:
    path = _CONVERTER.sub(r"{\g<name>}", route)
    if not path.startswith("/"):
        path = "/" + path
    return path


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None
