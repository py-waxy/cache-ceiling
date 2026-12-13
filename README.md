# cache-ceiling

Fail when a page stays cached longer than the API allows.

Django publishes how long a response may stay cached. A Next.js page, and the CDN in front of it, have to stay within that time. `cache-ceiling` compares the two and fails when a page keeps a response longer than the API allows. A page that caches for less time passes.

```text
cache-ceiling check --api api-ceilings.json --web web-ceilings.json

/products/[slug] caches for 3600s
/api/products/{slug}/ allows 60s
```

The API manifest is exported from Django. The web manifest lists each page, how long that page caches, and which API paths it reads. The check compares those files. It does not sit in the request path.

## Install

```sh
pip install cache-ceiling
```

The Django export uses the extra:

```sh
pip install "cache-ceiling[django]"
```

## Use

Mark the view with the longest time a shared cache may keep the response. The decorator sets `Cache-Control: public, max-age=60` and registers the view for export.

```python
from cache_ceiling import cache_ceiling

@cache_ceiling(60)
def product_detail(request, slug):
    ...
```

`0` means shared caches, including the Next.js page, must not keep the response.

Export the ceilings Django registered:

```sh
cache-ceiling export --output api-ceilings.json
```

```json
{
  "routes": [
    {"path": "/api/products/{slug}/", "ceiling_seconds": 60}
  ]
}
```

Declare the page in `web-ceilings.json`. Copy the API path from the export. A page that reads more than one route has to stay within the shortest of those ceilings.

```json
{
  "pages": [
    {
      "path": "/products/[slug]",
      "revalidate_seconds": 60,
      "shared_seconds": 60,
      "apis": ["/api/products/{slug}/"]
    }
  ]
}
```

`revalidate_seconds` is how long Next.js keeps the data. `shared_seconds` is how long the CDN keeps it. Omit `shared_seconds` when there is no separate CDN lifetime. `null` means the page or the CDN keeps the response until something else invalidates it, and that fails against a finite API ceiling.

```sh
cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

The command exits `0` when every listed page is within the ceiling and exits `1` when one is over. The text report names the page, the API path, and both numbers.

## What is compared

| | |
| --- | --- |
| API ceiling | Seconds from `@cache_ceiling` on the Django view. `0` forbids a shared cache. |
| Page | `revalidate_seconds` in the web manifest. This is the Next.js data cache lifetime. |
| CDN | `shared_seconds` in the web manifest, when the CDN lifetime is separate from the page. |

A page that lists several API paths is held to the smallest ceiling. An API route with no page pointing at it is left alone. A page that names an API path the export does not contain fails, because there is no ceiling to compare.

Paths are exact strings. The web manifest uses the Django path from the export, including `{slug}`. The Next.js page path is only there so the failure names the page.

## What this is for

`cache-ceiling` checks a freshness contract between a Django API and a Next.js app. Django's cache framework stores a computed response. Next.js `revalidate` and a CDN `Cache-Control` decide how long a copy is served. This compares those lifetimes.

The first release reads two manifest files and can export the API side from decorated Django views. It does not fetch production traffic, edit Next.js source, or change cache headers at the CDN.

## Status

The rules above are the contract for the first release. That release is specified in [docs/spec.md](docs/spec.md) and is not implemented yet.
