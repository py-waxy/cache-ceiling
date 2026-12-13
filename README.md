# cache-ceiling

![CI](https://github.com/py-waxy/cache-ceiling/actions/workflows/ci.yml/badge.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Django 4.2+](https://img.shields.io/badge/django-4.2%2B-green.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)

**Your API says 60s. Next.js revalidates for an hour. CI should catch that.**

```text
/products/[slug] caches for 3600s
/api/products/{slug}/ allows 60s
```

cache-ceiling reads `Cache-Control` from a live API, reads `revalidate` (and optional CDN TTL) from Next.js, and fails the build when the web stack outlives the API.

No view rewrites required. Discover probes headers; annotate pages; check in CI.

---

## How it works

```text
  API  ──discover──▶  api-ceilings.json  ─┐
                                          ├─▶  check  ──▶  exit 0 | 1 | 2
  Next ─generate──▶  web-ceilings.json  ─┘
```

| Step         | Description                                                           |
| ------------ | --------------------------------------------------------------------- |
| **Discover** | Probe a running API. Write ceilings from `max-age` / `no-store`.      |
| **Generate** | Scan Next.js for `export const revalidate` + `@cache-ceiling apis=…`. |
| **Check**    | Fail when page or CDN TTL exceeds the shortest linked API ceiling.    |

---

## 60-second try

```sh
git clone https://github.com/py-waxy/cache-ceiling.git
cd cache-ceiling
pip install -e .

cache-ceiling check \
  --api examples/pass/api-ceilings.json \
  --web examples/pass/web-ceilings.json
# → exit 0

cache-ceiling check \
  --api examples/fail/api-ceilings.json \
  --web examples/fail/web-ceilings.json
# → exit 1, report above
```

---

## Install

```sh
# Python CLI (+ Django for --urlconf / export)
pip install -e ".[django]"

# Next.js generate / verify
cd packages/web && npm install && npm run build && cd ../..
```

---

## 1. API ceilings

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

Walk the Django URLconf instead (still no decorator):

```sh
export DJANGO_SETTINGS_MODULE=myproject.settings
cache-ceiling discover \
  --base-url http://127.0.0.1:8000 \
  --urlconf \
  --output api-ceilings.json
```

| Header | Ceiling |
| --- | --- |
| `max-age=N` | `N` seconds |
| `no-store` | `0` |
| missing | skipped (`--strict` fails) |

Commit the JSON, or regenerate against staging in CI.

Optional: set Cache-Control with cache-ceiling

```python
from cache_ceiling import cache_ceiling, CacheCeilingMixin

@cache_ceiling(60)
def product_detail(request, slug):
    ...

class ProductDetail(CacheCeilingMixin, View):
    cache_ceiling_seconds = 60
```

```sh
export DJANGO_SETTINGS_MODULE=myproject.settings
cache-ceiling export --output api-ceilings.json
```



---

## 2. Next.js ceilings

```tsx
/** @cache-ceiling apis=/api/products/{slug}/ */
export const revalidate = 60;
```

Copy API paths exactly from `api-ceilings.json`. Comma-separate several APIs on one page.

```sh
cd packages/web

node dist/cli.js generate \
  --app /path/to/next-app \
  --output /path/to/web-ceilings.json

node dist/cli.js verify \
  --app /path/to/next-app \
  --web /path/to/web-ceilings.json
```

`shared_seconds` is an optional CDN TTL in the JSON; generate preserves it by page path. Example app: [`examples/next-app/`](examples/next-app/).

---

## 3. Check (local or CI)

```sh
# API manifest (or use a committed api-ceilings.json)
cache-ceiling discover \
  --base-url http://127.0.0.1:8000 \
  --paths-file api-paths.txt \
  --output api-ceilings.json

# Web manifest still matches source
cd packages/web
node dist/cli.js verify --app /path/to/next-app --web /path/to/web-ceilings.json
cd ../..

# Compare
cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

| Exit | `check` / `discover` | `cache-ceiling-web verify` |
| --- | --- | --- |
| `0` | OK / wrote manifest | Manifest matches source |
| `1` | Page/CDN over ceiling | Committed JSON drifted |
| `2` | Bad input / probe failure (`--strict`) | Scan/config error |

---

## Rules

| Rule | Behavior |
| --- | --- |
| Ceiling source | discover (`Cache-Control`) or `@cache_ceiling` / mixin |
| Several APIs | page held to the **shortest** ceiling |
| Unused API | silent |
| Unknown / empty `apis` | fail |
| Missing comment | `revalidate` without `@cache-ceiling apis=` fails generate/verify |

**Not in scope:** setting Next.js or CDN rules, rewriting Next source, scanning `fetch` revalidate options, importing Cloudflare config.

```python
from cache_ceiling import Finding, ManifestError, compare
```

## License

MIT. See [LICENSE](LICENSE).
