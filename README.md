# cache-ceiling

[![CI](https://github.com/py-waxy/cache-ceiling/actions/workflows/ci.yml/badge.svg)](https://github.com/py-waxy/cache-ceiling/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Django 4.2+](https://img.shields.io/badge/django-4.2%2B-green.svg)](https://www.djangoproject.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

Fail when a page stays cached longer than the API allows.

A Django API can say a response is fresh for 60 seconds while the Next.js page, or the CDN, keeps it for an hour. `cache-ceiling` compares those lifetimes. Over the ceiling fails. Shorter passes.

```text
cache-ceiling check --api api-ceilings.json --web web-ceilings.json

/products/[slug] caches for 3600s
/api/products/{slug}/ allows 60s
```

Django exports the API manifest. The Next.js app commits the web manifest. CI runs the check.

| Example | Result |
| --- | --- |
| [`examples/pass/`](examples/pass/) | Exit `0` — page and CDN stay within 60s |
| [`examples/fail/`](examples/fail/) | Exit `1` — page caches for 3600s against a 60s ceiling |

## Install

Requires Python 3.11+. **0.1.0** is the first public release. Install from GitHub until the package is on PyPI:

```sh
pip install git+https://github.com/py-waxy/cache-ceiling.git
```

For the Django decorator and `export` (Django 4.2+), clone and install the extra:

```sh
git clone https://github.com/py-waxy/cache-ceiling.git
cd cache-ceiling
pip install -e ".[django]"
```

## Use

### 1. Mark the API ceiling

`60` sets `Cache-Control: public, max-age=60`. `0` sets `no-store`.

```python
from cache_ceiling import cache_ceiling


@cache_ceiling(60)
def product_detail(request, slug):
    ...
```

### 2. Export the API manifest

`export` requires `DJANGO_SETTINGS_MODULE` to point at your Django settings module (including the URLconf that routes the decorated views).

```sh
export DJANGO_SETTINGS_MODULE=myproject.settings
cache-ceiling export --output api-ceilings.json
```

```json
{
  "routes": [
    {
      "path": "/api/products/{slug}/",
      "ceiling_seconds": 60
    }
  ]
}
```

### 3. Declare the page

Copy API paths from the export exactly, including `{slug}`.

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

| Field | Meaning |
| --- | --- |
| `path` | Next.js page path (used in the report) |
| `revalidate_seconds` | Next.js data-cache lifetime |
| `shared_seconds` | CDN lifetime; omit when unused |
| `apis` | Django paths from the export |

`null` means until invalidated, and fails against a finite ceiling.

### 4. Run the check

```sh
cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

| Exit code | Meaning |
| --- | --- |
| `0` | Every listed page is within its ceiling |
| `1` | At least one page or CDN lifetime is over |
| `2` | Manifest missing, invalid, or incomplete; or `export` misconfigured |

The report names the page, the API path, and both durations.

## Library API

For in-process checks, these names are public:

```python
from cache_ceiling import Finding, ManifestError, compare

findings = compare("api-ceilings.json", "web-ceilings.json")
```

`compare` returns a list of `Finding`. Invalid manifests raise `ManifestError`.

## Rules

| Rule | Behavior |
| --- | --- |
| Ceiling | Seconds from `@cache_ceiling`. `0` forbids a shared cache. |
| Several APIs | The page is held to the shortest ceiling. |
| Unused API | Silent. |
| Unknown / empty `apis` | Fail. |

## Scope

V1 compares committed manifests and exports ceilings from decorated Django function views. A page that reads several API routes is covered by tests; there is no second example fixture for that case. It does not fetch production URLs, scan Next.js source, or change CDN settings.

Full contract: [docs/spec.md](docs/spec.md).

## License

MIT. See [LICENSE](LICENSE).
