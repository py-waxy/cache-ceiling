from __future__ import annotations

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from cache_ceiling.django import (
    cache_ceiling,
    clear_registry,
    registered_ceilings,
    restore_registry,
)


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    snapshot = registered_ceilings()
    clear_registry()
    yield
    restore_registry(snapshot)


def test_decorator_sets_public_max_age() -> None:
    @cache_ceiling(60)
    def view(request):  # noqa: ANN001, ANN202
        return HttpResponse("ok")

    response = view(RequestFactory().get("/"))
    assert response["Cache-Control"] == "public, max-age=60"
    assert response.content == b"ok"


def test_decorator_zero_sets_no_store() -> None:
    @cache_ceiling(0)
    def view(request):  # noqa: ANN001, ANN202
        return HttpResponse("ok")

    response = view(RequestFactory().get("/"))
    assert response["Cache-Control"] == "no-store"


def test_negative_seconds_raises_at_decoration() -> None:
    with pytest.raises(ValueError, match="non-negative"):

        @cache_ceiling(-1)
        def view(request):  # noqa: ANN001, ANN202
            return HttpResponse("ok")


def test_non_integer_seconds_raises_at_decoration() -> None:
    with pytest.raises(TypeError, match="non-negative"):

        @cache_ceiling(1.5)  # type: ignore[arg-type]
        def view(request):  # noqa: ANN001, ANN202
            return HttpResponse("ok")


def test_cache_ceiling_is_loaded_lazily() -> None:
    import cache_ceiling

    assert callable(cache_ceiling.compare)
    assert callable(cache_ceiling.cache_ceiling)


def test_registry_records_wrapped_view() -> None:
    @cache_ceiling(15)
    def view(request):  # noqa: ANN001, ANN202
        return HttpResponse("ok")

    assert registered_ceilings()[view] == 15
