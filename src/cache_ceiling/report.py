"""Text reports for cache-ceiling findings."""

from __future__ import annotations

from cache_ceiling.compare import Finding


def render(findings: list[Finding]) -> str:
    """Render findings as the README text report."""
    if not findings:
        return ""
    blocks: list[str] = []
    for finding in findings:
        cache = (
            "until invalidated"
            if finding.cache_seconds is None
            else f"{finding.cache_seconds}s"
        )
        blocks.append(
            f"{finding.page_path} caches for {cache}\n"
            f"{finding.api_path} allows {finding.ceiling_seconds}s"
        )
    return "\n\n".join(blocks)
