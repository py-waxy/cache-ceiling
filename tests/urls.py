from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.urls import path
from django.views import View

from cache_ceiling.django import CacheCeilingMixin, cache_ceiling


@cache_ceiling(60)
def product_detail(request: HttpRequest, slug: str) -> HttpResponse:
    return HttpResponse(f"product:{slug}")


@cache_ceiling(0)
def private_detail(request: HttpRequest) -> HttpResponse:
    return HttpResponse("private")


def undecorated(request: HttpRequest) -> HttpResponse:
    return HttpResponse("plain")


class CategoryDetail(CacheCeilingMixin, View):
    cache_ceiling_seconds = 30

    def get(self, request: HttpRequest, slug: str) -> HttpResponse:
        return HttpResponse(f"category:{slug}")


category_detail = CategoryDetail.as_view()


urlpatterns = [
    path("api/products/<slug:slug>/", product_detail),
    path("api/private/", private_detail),
    path("api/plain/", undecorated),
    path("api/categories/<slug:slug>/", category_detail),
]
