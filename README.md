# cache-ceiling

[![CI](https://github.com/py-waxy/cache-ceiling/actions/workflows/ci.yml/badge.svg)](https://github.com/py-waxy/cache-ceiling/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Django 4.2+](https://img.shields.io/badge/django-4.2%2B-green.svg)](https://www.djangoproject.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

Fail when a page stays cached longer than the API allows.

Django (or anything in front of it) returns `Cache-Control`. Next.js sets `revalidate`. `cache-ceiling` compares those lifetimes in CI. You do **not** need to edit API view files to get started: discover reads the headers your API already sends.

```text
cache-ceiling check --api api-ceilings.json --web web-ceilings.json

/products/[slug] caches for 3600s
/api/products/{slug}/ allows 60s
```

## How it works

1. **API ceilings** — `discover` probes a running API and writes `api-ceilings.json` from `Cache-Control` (`max-age` / `no-store`).
2. **Web ceilings** — `cache-ceiling-web` reads Next.js `export const revalidate` (plus an `apis` comment) into `web-ceilings.json`.
3. **Check** — fails if a page or declared CDN TTL is longer than the API ceiling.

The check does not set Next.js or CDN rules. Optional Django helpers can set API `Cache-Control` if you want this tool to own the header.

## Quick try

```sh
pip install git+https://github.com/py-waxy/cache-ceiling.git
cache-ceiling check --api examples/pass/api-ceilings.json --web examples/pass/web-ceilings.json
cache-ceiling check --api examples/fail/api-ceilings.json --web examples/fail/web-ceilings.json
```

## Install

```sh
git clone https://github.com/py-waxy/cache-ceiling.git
cd cache-ceiling
pip install -e ".[django]"
cd packages/web && npm install && npm run build && cd ../..
```

## API ceilings (no view edits)

Point discover at a running API. Paths file (one route per line; `{slug}` is fine):

```text
/api/products/{slug}/
/api/private/
```

```sh
cache-ceiling discover \
  --base-url http://127.0.0.1:8000 \
  --paths-file api-paths.txt \
  --output api-ceilings.json
```

Or walk every route in the Django URLconf (still no decorator required):

```sh
export DJANGO_SETTINGS_MODULE=myproject.settings
cache-ceiling discover \
  --base-url http://127.0.0.1:8000 \
  --urlconf \
  --output api-ceilings.json
```

`no-store` becomes `ceiling_seconds: 0`. Missing headers are skipped (use `--strict` to fail instead). Commit the JSON, or regenerate it in CI against staging.

### Optional: set the header with cache-ceiling

```python
from cache_ceiling import cache_ceiling, CacheCeilingMixin

@cache_ceiling(60)
def product_detail(request, slug):
    ...

class ProductDetail(CacheCeilingMixin, View):
    cache_ceiling_seconds = 60
```

Then `cache-ceiling export --output api-ceilings.json` reads the registry instead of probing.

## Next.js ceilings

```tsx
/** @cache-ceiling apis=/api/products/{slug}/ */
export const revalidate = 60;
```

Use paths exactly as they appear in `api-ceilings.json`. Several APIs: comma-separated; the page is held to the shortest ceiling.

```sh
cd packages/web
node dist/cli.js generate --app /path/to/next-app --output /path/to/web-ceilings.json
node dist/cli.js verify --app /path/to/next-app --web /path/to/web-ceilings.json
```

`shared_seconds` is an optional CDN TTL in the JSON. Generate preserves it by page path; nothing is read from Cloudflare automatically. See [`examples/next-app/`](examples/next-app/).

## Run checks

```sh
cache-ceiling discover --base-url http://127.0.0.1:8000 --paths-file api-paths.txt --output api-ceilings.json
cd packages/web && node dist/cli.js verify --app ../../apps/web --web ../../web-ceilings.json
cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

CI sketch:

```yaml
- run: cache-ceiling discover --base-url "$API_BASE_URL" --paths-file api-paths.txt --output api-ceilings.json
- working-directory: packages/web
  run: npm ci && npm run build && node dist/cli.js verify --app ../../apps/web --web ../../web-ceilings.json
- run: cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

| Exit | `check` / `discover` | `cache-ceiling-web verify` |
| --- | --- | --- |
| `0` | OK / wrote manifest | Manifest matches source |
| `1` | Page/CDN over ceiling | Committed JSON drifted |
| `2` | Bad input / probe failure (`--strict`) | Scan/config error |

## Reference

```python
from cache_ceiling import Finding, ManifestError, compare
```

| Rule | Behavior |
| --- | --- |
| Ceiling | From discover (`Cache-Control`) or `@cache_ceiling` / mixin |
| Several APIs | Page held to the shortest ceiling |
| Unused API | Silent |
| Unknown / empty `apis` | Fail |
| Next without comment | `revalidate` without `@cache-ceiling apis=` fails generate/verify |

Does not rewrite Next.js source, scan `fetch` revalidate options, or import Cloudflare rules.

## License

MIT. See [LICENSE](LICENSE).
