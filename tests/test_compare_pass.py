from __future__ import annotations

from pathlib import Path

from cache_ceiling.compare import compare

ROOT = Path(__file__).resolve().parents[1]
PASS = ROOT / "examples" / "pass"


def test_examples_pass_yields_no_findings() -> None:
    findings = compare(PASS / "api-ceilings.json", PASS / "web-ceilings.json")
    assert findings == []


def test_shorter_page_lifetime_passes() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 30,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    assert compare(api, web) == []


def test_unused_api_route_is_silent() -> None:
    api = {
        "routes": [
            {"path": "/api/products/{slug}/", "ceiling_seconds": 60},
            {"path": "/api/unused/", "ceiling_seconds": 10},
        ]
    }
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    assert compare(api, web) == []


def test_compare_module_does_not_import_django() -> None:
    import cache_ceiling.compare as compare_module

    assert "django" not in compare_module.__dict__
