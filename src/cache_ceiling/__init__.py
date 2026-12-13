"""Check that a page never stays cached longer than the API allows.

The public contract is README.md.
"""

from __future__ import annotations

from typing import Any

from cache_ceiling.compare import Finding, ManifestError, compare

__version__ = "0.1.0"

__all__ = [
    "CacheCeilingMixin",
    "Finding",
    "ManifestError",
    "cache_ceiling",
    "compare",
]


def __getattr__(name: str) -> Any:
    if name == "cache_ceiling":
        from cache_ceiling.django import cache_ceiling

        return cache_ceiling
    if name == "CacheCeilingMixin":
        from cache_ceiling.django import CacheCeilingMixin

        return CacheCeilingMixin
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
