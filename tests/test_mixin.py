from __future__ import annotations

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import RequestFactory
from django.views import View

from cache_ceiling.django import (
    CacheCeilingMixin,
    clear_registry,
    registered_ceilings,
    restore_registry,
)
from cache_ceiling.export import export_manifest


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    snapshot = registered_ceilings()
    clear_registry()
    yield
    restore_registry(snapshot)


def test_mixin_sets_public_max_age() -> None:
    class Sample(CacheCeilingMixin, View):
        cache_ceiling_seconds = 60

        def get(self, request: HttpRequest) -> HttpResponse:
            return HttpResponse("ok")

    view = Sample.as_view()
    response = view(RequestFactory().get("/"))
    assert response["Cache-Control"] == "public, max-age=60"
    assert response.content == b"ok"


def test_mixin_zero_sets_no_store() -> None:
    class Sample(CacheCeilingMixin, View):
        cache_ceiling_seconds = 0

        def get(self, request: HttpRequest) -> HttpResponse:
            return HttpResponse("ok")

    response = Sample.as_view()(RequestFactory().get("/"))
    assert response["Cache-Control"] == "no-store"


def test_mixin_requires_seconds() -> None:
    class Sample(CacheCeilingMixin, View):
        def get(self, request: HttpRequest) -> HttpResponse:
            return HttpResponse("ok")

    with pytest.raises(TypeError, match="cache_ceiling_seconds"):
        Sample.as_view()


def test_mixin_view_exports_through_urlconf() -> None:
    import tests.urls as urls

    restore_registry(
        {
            urls.product_detail: 60,
            urls.private_detail: 0,
            urls.category_detail: 30,
        }
    )
    manifest = export_manifest()
    routes = {route["path"]: route["ceiling_seconds"] for route in manifest["routes"]}
    assert routes["/api/categories/{slug}/"] == 30
