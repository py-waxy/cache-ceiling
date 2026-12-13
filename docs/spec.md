# Spec: cache-ceiling — V1

The public contract is [README.md](../README.md). This spec says how V1 meets it.

## Objective

A developer running a Django API and a Next.js frontend can fail a check when a page or a CDN keeps a response longer than the API allows.

The user maintains both sides. Success is a command that exits `1` on the failing example in `examples/fail/` and exits `0` on `examples/pass/`, with a text report that names the page, the API path, and both durations.

V1 compares manifest files. Django's cache framework, Next.js fetch cache, and the CDN keep doing their own work. This tool checks that the published lifetimes agree.

## Tech Stack

- Python 3.11+
- Django 4.2+ for the export extra only
- pytest for the package tests
- No runtime dependency for `check`. Django is optional and used by the decorator and `export`

Next.js is not a Python dependency. V1 reads a JSON manifest the Next.js app commits. A TypeScript package and a source scanner for `export const revalidate` are out of V1.

## Commands

```sh
# Install the project and test dependencies
pip install -e ".[dev]"

# Tests
pytest

# Lint
ruff check .
ruff format --check .

# Compare manifests
cache-ceiling check --api api-ceilings.json --web web-ceilings.json

# Write the API manifest from decorated Django views
cache-ceiling export --output api-ceilings.json
```

There is no dev server. The package is a library and a command-line check.

## Project Structure

```text
src/cache_ceiling/      Package: compare, Django decorator, export, CLI
tests/                  Pytest cases, using the examples as fixtures
examples/pass/          API and web manifests that agree
examples/fail/          A page that caches for 3600s against a 60s API ceiling
docs/                   Spec, plan, and task list
README.md               Public contract
```

The import path is `cache_ceiling`. The distribution name is `cache-ceiling`. The command is `cache-ceiling`.

## Code Style

Public usage matches the README:

```python
from cache_ceiling import cache_ceiling

@cache_ceiling(60)
def product_detail(request, slug):
    ...
```

```sh
cache-ceiling export --output api-ceilings.json
cache-ceiling check --api api-ceilings.json --web web-ceilings.json
```

- `cache_ceiling(seconds)` accepts one non-negative integer. `0` means shared caches must not keep the response.
- The decorator sets `Cache-Control: public, max-age=<seconds>` on the response it returns. `seconds=0` sets `Cache-Control: no-store`.
- Manifest paths are strings. Comparison is exact. No globbing and no conversion between `{slug}` and `[slug]`.
- `revalidate_seconds` and `shared_seconds` are non-negative integers, or `null` for "until invalidated."
- Ruff formats the package. Names are verbs for functions and nouns for manifests and findings.

## Testing Strategy

pytest. Tests live in `tests/`. The compare tests load `examples/pass/` and `examples/fail/` and do not need Django. Decorator and export tests use Django's test client and a URLconf in `tests/`.

Required cases:

- The failing example reports `/products/[slug]`, `/api/products/{slug}/`, `3600`, and `60`, and the process result is a failure.
- The passing example, where the page and the CDN are both `60` against a `60` ceiling, produces no findings.
- A page at `30` against a ceiling of `60` passes. Shorter than the ceiling is allowed.
- A page that lists two API paths fails when it exceeds the shorter ceiling, and the finding names that shorter route.
- `revalidate_seconds: null` against a finite ceiling fails. The same rule applies to `shared_seconds: null`.
- A page that names an API path absent from the API manifest fails.
- An API route with no page pointing at it produces no finding.
- A page with an empty `apis` list fails.
- `@cache_ceiling(60)` on a Django view sets `public, max-age=60`. `@cache_ceiling(0)` sets `no-store`.
- `export` writes the path Django reversed for that view and the seconds passed to the decorator.
- A negative number, a missing file, or a manifest that is not the documented shape fails the command before any comparison result is treated as success.

Coverage target: compare, the decorator header, and export are covered by these cases. A live Next.js app is not required for V1.

## Boundaries

- Always: Fail when a declared page or CDN lifetime is greater than the API ceiling. Allow a shorter lifetime. Treat `0` and `no-store` as "do not keep." Treat `null` as longer than every finite ceiling. Compare API paths as exact strings. Leave undecorated Django routes out of the export.
- Ask first: Adding a required runtime dependency, supporting a Django version below 4.2, or changing the `cache_ceiling()` signature or the manifest keys in the README.
- Never: Fetch production URLs, rewrite Next.js source, call a CDN API, or store cache entries. Infer a ceiling from a view that is not decorated. Convert Next.js route syntax into Django path syntax. Treat a missing web manifest entry as proof the page is uncached.

## Success Criteria

- [ ] `cache-ceiling check` on `examples/fail/` exits `1` and the report contains the page path, the API path, `3600`, and `60`.
- [ ] `cache-ceiling check` on `examples/pass/` exits `0` and prints no finding.
- [ ] A page lifetime below the ceiling passes, including `0` against any ceiling.
- [ ] With two API paths, the page is held to the smaller ceiling, and the finding names the path that was exceeded.
- [ ] `null` for `revalidate_seconds` or `shared_seconds` fails against a finite ceiling, including `0`.
- [ ] An unknown API path and an empty `apis` list each fail. An unused API route does not.
- [ ] `@cache_ceiling(60)` responds with `Cache-Control: public, max-age=60`. `@cache_ceiling(0)` responds with `Cache-Control: no-store`.
- [ ] `export` writes `path` and `ceiling_seconds` for each decorated view, using the path from Django's URL resolver.
- [ ] Invalid manifests and missing files exit with an error and are not reported as a passed check.

## Out of Scope (Deferred)

- Reading `export const revalidate` or `fetch(..., { next: { revalidate } })` out of a Next.js tree.
- An npm package that writes `web-ceilings.json` from the Next.js app.
- `s-maxage`, `private`, and `stale-while-revalidate`. V1's shared lifetime is `max-age`, or `no-store` when the ceiling is `0`.
- Per-header `Vary` and per-cookie cache keys.
- Calling Cloudflare, Vercel, or any other CDN to read live rules.
- A production middleware that blocks responses. The check runs in CI against committed manifests.

## Open Questions

- Should `export` require a Django settings module already on `DJANGO_SETTINGS_MODULE`, or take `--settings`?
- The web manifest is hand-written in V1. Is a second example worth adding where one page reads two API routes, or is that case tests-only?
