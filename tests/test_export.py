from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.http import HttpRequest, HttpResponse

from cache_ceiling.compare import compare
from cache_ceiling.django import cache_ceiling, registered_ceilings, restore_registry
from cache_ceiling.export import ExportError, export_manifest, write_manifest


@pytest.fixture(autouse=True)
def _restore_url_ceilings() -> None:
    import tests.urls as urls

    snapshot = registered_ceilings()
    restore_registry(
        {
            **snapshot,
            urls.product_detail: 60,
            urls.private_detail: 0,
            urls.category_detail: 30,
        }
    )
    yield
    restore_registry(snapshot)


def test_export_writes_resolver_paths_and_ceilings() -> None:
    manifest = export_manifest()
    routes = {route["path"]: route["ceiling_seconds"] for route in manifest["routes"]}
    assert routes["/api/products/{slug}/"] == 60
    assert routes["/api/private/"] == 0
    assert routes["/api/categories/{slug}/"] == 30
    assert "/api/plain/" not in routes


def test_undecorated_routed_view_is_omitted() -> None:
    paths = [route["path"] for route in export_manifest()["routes"]]
    assert "/api/plain/" not in paths


def test_decorated_view_without_route_raises() -> None:
    @cache_ceiling(10)
    def orphan(request: HttpRequest) -> HttpResponse:
        return HttpResponse("orphan")

    with pytest.raises(ExportError, match="no route"):
        export_manifest()


def test_write_manifest_is_accepted_by_compare(tmp_path: Path) -> None:
    output = tmp_path / "api-ceilings.json"
    write_manifest(output)
    data = json.loads(output.read_text(encoding="utf-8"))
    assert "routes" in data
    web = {
        "pages": [
            {
                "path": "/products/[slug]",
                "revalidate_seconds": 60,
                "apis": ["/api/products/{slug}/"],
            }
        ]
    }
    assert compare(data, web) == []
