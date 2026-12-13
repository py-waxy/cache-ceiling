from __future__ import annotations

import pytest

from cache_ceiling.compare import Finding, ManifestError, compare


def test_two_api_paths_held_to_shorter_ceiling() -> None:
    api = {
        "routes": [
            {"path": "/api/products/{slug}/", "ceiling_seconds": 60},
            {"path": "/api/inventory/{slug}/", "ceiling_seconds": 30},
        ]
    }
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 45,
                "apis": [
                    "/api/products/{slug}/",
                    "/api/inventory/{slug}/",
                ],
            }
        ]
    }
    findings = compare(api, web)
    assert findings == [
        Finding(
            page_path="/products/[slug]",
            api_path="/api/inventory/{slug}/",
            cache_seconds=45,
            ceiling_seconds=30,
            source="page",
        )
    ]


def test_page_exceeding_two_ceilings_names_each_path() -> None:
    api = {
        "routes": [
            {"path": "/api/products/{slug}/", "ceiling_seconds": 60},
            {"path": "/api/inventory/{slug}/", "ceiling_seconds": 30},
        ]
    }
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 120,
                "apis": [
                    "/api/products/{slug}/",
                    "/api/inventory/{slug}/",
                ],
            }
        ]
    }
    findings = compare(api, web)
    api_paths = {finding.api_path for finding in findings}
    assert api_paths == {
        "/api/products/{slug}/",
        "/api/inventory/{slug}/",
    }


def test_null_revalidate_fails_against_finite_ceiling() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 0}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": None,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    findings = compare(api, web)
    assert findings == [
        Finding(
            page_path="/products/[slug]",
            api_path="/api/products/{slug}/",
            cache_seconds=None,
            ceiling_seconds=0,
            source="page",
        )
    ]


def test_null_shared_fails_against_finite_ceiling() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 30,
                "shared_seconds": None,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    findings = compare(api, web)
    assert findings == [
        Finding(
            page_path="/products/[slug]",
            api_path="/api/products/{slug}/",
            cache_seconds=None,
            ceiling_seconds=60,
            source="cdn",
        )
    ]


def test_unknown_api_path_raises() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": ["/api/missing/"],
            }
        ]
    }
    with pytest.raises(ManifestError, match="unknown API path"):
        compare(api, web)


def test_empty_apis_raises() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": [],
            }
        ]
    }
    with pytest.raises(ManifestError, match="apis must not be empty"):
        compare(api, web)


def test_negative_ceiling_raises() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/", "ceiling_seconds": -1}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    with pytest.raises(ManifestError, match="non-negative"):
        compare(api, web)


def test_missing_required_key_raises() -> None:
    api = {"routes": [{"path": "/api/products/{slug}/"}]}
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    with pytest.raises(ManifestError, match="ceiling_seconds"):
        compare(api, web)


def test_missing_file_raises() -> None:
    with pytest.raises(ManifestError, match="not found"):
        compare("missing-api.json", "missing-web.json")
