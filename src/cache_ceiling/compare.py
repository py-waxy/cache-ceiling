"""Compare API and web cache-ceiling manifests."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ManifestError(Exception):
    """Raised when a manifest is missing, malformed, or incomplete."""


@dataclass(frozen=True)
class Finding:
    """One page or CDN lifetime that exceeds an API ceiling."""

    page_path: str
    api_path: str
    cache_seconds: int | None
    ceiling_seconds: int
    source: str  # "page" or "cdn"


@dataclass(frozen=True)
class _Page:
    path: str
    revalidate_seconds: int | None
    shared_seconds: int | None
    has_shared: bool
    apis: tuple[str, ...]


def compare(
    api: dict[str, Any] | str | Path,
    web: dict[str, Any] | str | Path,
) -> list[Finding]:
    """Return findings for every page or CDN lifetime over its API ceiling."""
    api_manifest = _load_manifest(api)
    web_manifest = _load_manifest(web)
    routes = _parse_api_routes(api_manifest)
    pages = _parse_web_pages(web_manifest)
    findings: list[Finding] = []
    for page in pages:
        findings.extend(_findings_for_page(page, routes))
    return findings


def _load_manifest(value: dict[str, Any] | str | Path) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    path = Path(value)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ManifestError(f"manifest not found: {path}") from exc
    except OSError as exc:
        raise ManifestError(f"cannot read manifest: {path}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ManifestError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"manifest must be a JSON object: {path}")
    return data


def _parse_api_routes(manifest: dict[str, Any]) -> dict[str, int]:
    if "routes" not in manifest:
        raise ManifestError("API manifest missing required key: routes")
    routes = manifest["routes"]
    if not isinstance(routes, list):
        raise ManifestError("API manifest routes must be a list")
    out: dict[str, int] = {}
    for index, route in enumerate(routes):
        if not isinstance(route, dict):
            raise ManifestError(f"API route {index} must be an object")
        if "path" not in route:
            raise ManifestError(f"API route {index} missing required key: path")
        if "ceiling_seconds" not in route:
            raise ManifestError(
                f"API route {index} missing required key: ceiling_seconds"
            )
        path = route["path"]
        if not isinstance(path, str) or not path:
            raise ManifestError(f"API route {index} path must be a non-empty string")
        ceiling = _require_non_negative_int(
            route["ceiling_seconds"],
            f"API route {index} ceiling_seconds",
        )
        out[path] = ceiling
    return out


def _parse_web_pages(manifest: dict[str, Any]) -> list[_Page]:
    if "pages" not in manifest:
        raise ManifestError("web manifest missing required key: pages")
    pages = manifest["pages"]
    if not isinstance(pages, list):
        raise ManifestError("web manifest pages must be a list")
    out: list[_Page] = []
    for index, page in enumerate(pages):
        if not isinstance(page, dict):
            raise ManifestError(f"web page {index} must be an object")
        for key in ("path", "revalidate_seconds", "apis"):
            if key not in page:
                raise ManifestError(f"web page {index} missing required key: {key}")
        path = page["path"]
        if not isinstance(path, str) or not path:
            raise ManifestError(f"web page {index} path must be a non-empty string")
        revalidate = _require_lifetime(
            page["revalidate_seconds"],
            f"web page {index} revalidate_seconds",
        )
        has_shared = "shared_seconds" in page
        shared = None
        if has_shared:
            shared = _require_lifetime(
                page["shared_seconds"],
                f"web page {index} shared_seconds",
            )
        apis = page["apis"]
        if not isinstance(apis, list):
            raise ManifestError(f"web page {index} apis must be a list")
        if len(apis) == 0:
            raise ManifestError(f"web page {index} apis must not be empty")
        for api_index, api_path in enumerate(apis):
            if not isinstance(api_path, str) or not api_path:
                raise ManifestError(
                    f"web page {index} apis[{api_index}] must be a non-empty string"
                )
        out.append(
            _Page(
                path=path,
                revalidate_seconds=revalidate,
                shared_seconds=shared,
                has_shared=has_shared,
                apis=tuple(apis),
            )
        )
    return out


def _require_non_negative_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ManifestError(f"{label} must be a non-negative integer")
    if value < 0:
        raise ManifestError(f"{label} must be a non-negative integer")
    return value


def _require_lifetime(value: Any, label: str) -> int | None:
    if value is None:
        return None
    return _require_non_negative_int(value, label)


def _findings_for_page(page: _Page, routes: dict[str, int]) -> list[Finding]:
    findings: list[Finding] = []
    lifetimes: list[tuple[str, int | None]] = [
        ("page", page.revalidate_seconds),
    ]
    if page.has_shared:
        lifetimes.append(("cdn", page.shared_seconds))
    for api_path in page.apis:
        if api_path not in routes:
            raise ManifestError(f"page {page.path} names unknown API path: {api_path}")
        ceiling = routes[api_path]
        for source, lifetime in lifetimes:
            if not _exceeds(lifetime, ceiling):
                continue
            findings.append(
                Finding(
                    page_path=page.path,
                    api_path=api_path,
                    cache_seconds=lifetime,
                    ceiling_seconds=ceiling,
                    source=source,
                )
            )
    return findings


def _exceeds(lifetime: int | None, ceiling: int) -> bool:
    if lifetime is None:
        return True
    return lifetime > ceiling
