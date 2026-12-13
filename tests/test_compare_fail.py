from __future__ import annotations

from pathlib import Path

from cache_ceiling.compare import Finding, compare
from cache_ceiling.report import render

ROOT = Path(__file__).resolve().parents[1]
FAIL = ROOT / "examples" / "fail"


def test_examples_fail_names_page_api_and_durations() -> None:
    findings = compare(FAIL / "api-ceilings.json", FAIL / "web-ceilings.json")
    assert (
        Finding(
            page_path="/products/[slug]",
            api_path="/api/products/{slug}/",
            cache_seconds=3600,
            ceiling_seconds=60,
            source="page",
        )
        in findings
    )
    assert (
        Finding(
            page_path="/products/[slug]",
            api_path="/api/products/{slug}/",
            cache_seconds=3600,
            ceiling_seconds=60,
            source="cdn",
        )
        in findings
    )
    text = render(findings)
    assert "/products/[slug]" in text
    assert "/api/products/{slug}/" in text
    assert "3600s" in text
    assert "60s" in text


def test_shared_seconds_over_ceiling_when_page_is_within() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 30,
                "shared_seconds": 120,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    findings = compare(api, web)
    assert findings == [
        Finding(
            page_path="/products/[slug]",
            api_path="/api/products/{slug}/",
            cache_seconds=120,
            ceiling_seconds=60,
            source="cdn",
        )
    ]


def test_zero_page_lifetime_passes() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 0,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    assert compare(api, web) == []
