from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.urls import path

from cache_ceiling.django import cache_ceiling


@cache_ceiling(60)
def product_detail(request: HttpRequest, slug: str) -> HttpResponse:
    return HttpResponse(f"product:{slug}")


@cache_ceiling(0)
def private_detail(request: HttpRequest) -> HttpResponse:
    return HttpResponse("private")


def undecorated(request: HttpRequest) -> HttpResponse:
    return HttpResponse("plain")


urlpatterns = [
    path("api/products/<slug:slug>/", product_detail),
    path("api/private/", private_detail),
    path("api/plain/", undecorated),
]
