# Implementation Plan: cache-ceiling V1

Source spec: [spec.md](spec.md)

## Overview

Build a library whose check compares two JSON manifests and returns findings. A Django decorator registers a view, sets `Cache-Control`, and gives `export` the rows for the API manifest. The CLI is a thin wrapper over those two operations. The Next.js app is represented only by the web manifest it commits.

## Architecture Decisions

- **Two files.** `check` reads an API manifest and a web manifest. It does not import Django and it does not open a Next.js project. Findings are plain data: page path, API path, page or CDN seconds, ceiling seconds, and a reason.
- **Shorter is allowed.** A finding exists only when `revalidate_seconds` or `shared_seconds` is greater than the ceiling, or either value is `null`. `0` on the page passes. The page ceiling is the minimum `ceiling_seconds` among the API paths it lists. The finding names the API path that set that minimum when the page exceeds it. When the page exceeds more than one path, name each exceeded path.
- **Exact paths.** API paths are compared as strings. The web manifest copies `path` from the export. The Next.js `path` is display text for the report.
- **Incomplete declarations fail.** An unknown API path, an empty `apis` list, a missing file, or a shape that does not match the README fails. An API route that no page lists is silent.
- **Decorator is the registry.** `@cache_ceiling(seconds)` wraps a function view, stores the view and the integer, and sets the header on the way out. `seconds` is a non-negative int. `0` writes `Cache-Control: no-store`. Any other value writes `Cache-Control: public, max-age=<seconds>`. Class-based views are out of V1; a function view is enough to export a real path.
- **Export uses the URLconf.** `export` resolves each registered view through Django's URL resolver and writes `{"routes": [{"path", "ceiling_seconds"}]}`. The path uses Django's `{converter}` form. A registered view with no route is an export error. Undecorated routes are omitted.
- **Versions.** Python 3.11+. Django 4.2+ only inside the `django` extra. Tests for compare do not install behavior from Django. Tests for the decorator use Django's test client.
- **Packaging.** `src/cache_ceiling`, hatchling, no `INSTALLED_APPS`. The `cache-ceiling` script points at the CLI. Compare has no third-party dependency.

## Task List

Full acceptance criteria, verification, and file lists are in [todo.md](todo.md).

### Phase 1: Compare two manifests

- [ ] Task 1: Package skeleton and a passing check
- [ ] Task 2: Fail when the page or the CDN is over the ceiling
- [ ] Task 3: Several API paths, `null`, and incomplete declarations

### Checkpoint: Compare

- [ ] `examples/pass/` produces no findings and `examples/fail/` produces the README finding
- [ ] Shorter lifetimes pass, and a missing API path fails

### Phase 2: Django export

- [ ] Task 4: Decorator sets `Cache-Control` and registers the view
- [ ] Task 5: Export writes resolver paths for registered views

### Checkpoint: API manifest

- [ ] A decorated view's response header matches the seconds passed in
- [ ] Export output is a valid API manifest for `check`

### Phase 3: CLI

- [ ] Task 6: `cache-ceiling check` and `cache-ceiling export` match the README

### Checkpoint: V1 contract

- [ ] Every success criterion in [spec.md](spec.md) is covered by a test
- [ ] `ruff check .` and `pytest` pass
- [ ] README examples match the implemented signatures

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Django path converters render differently from the manifest string people expect | High | Export uses the resolver's route pattern, and tests assert that string |
| A decorator that replaces `Cache-Control` hides a header the view set itself | Medium | V1 documents that the decorator owns the header. Views that set their own header are not how a route enters the manifest |
| `null` and `0` get mixed up | High | Tests cover both. `0` passes. `null` fails against every finite ceiling |
| Class-based DRF views are what the app actually uses | Medium | V1 ships function views. A mixin waits until the function path exports a correct manifest |
| The web manifest drifts because nobody regenerates it | Medium | The check fails closed on unknown paths and empty `apis`. Generation from Next.js source stays deferred |

## Open Questions

None that block Task 1. `--settings` versus `DJANGO_SETTINGS_MODULE` is decided in Task 5: require `DJANGO_SETTINGS_MODULE`, and add a flag only if the tests cannot run without it.

## Parallelization

Tasks 1 through 3 can be one session on `compare`. Tasks 4 and 5 are a second session on the Django extra. Task 6 wires the CLI after both exist. Do not split Task 1 and Task 2 across sessions that edit the finding model at the same time.
