# Pre-rollout lock-in: `cache-ceiling`

Research date: 2026-12-13  
Repo: `/Users/gagemanning/Projects/active/cache-ceiling`  
Remote: https://github.com/py-waxy/cache-ceiling

## Goal restatement

`cache-ceiling` is a public Python package that fails CI when a Next.js page or CDN lifetime exceeds the Django API ceiling. V1 compares two JSON manifests, exports ceilings from decorated Django function views, and exposes `cache-ceiling check` / `cache-ceiling export`. Before a public rollout (git install today; PyPI implied by packaging shape), the project should freeze testing gates, lint/format rules that CI actually passes, packaging metadata, CI matrix coverage for claimed support, and the README/spec contract relative to what the code implements.

## Already locked in

These are present in the repo and enforced by code, tests, or CI config (except where noted).

### Product / public contract

- README is the public contract; `docs/spec.md` defines V1 success criteria; all nine success criteria are checked off in the spec. ([`README.md`](../../README.md), [`docs/spec.md`](../spec.md) § Success Criteria)
- Distribution name `cache-ceiling`, import `cache_ceiling`, console script `cache-ceiling` → `cache_ceiling.cli:main`. ([`pyproject.toml`](../../pyproject.toml) `[project]` / `[project.scripts]`; wheel `entry_points.txt` verified via `python -m build`)
- Manifest shapes, exit codes `0` / `1` / `2`, decorator header rules (`public, max-age=N` / `no-store` for `0`), exact path comparison, and deferred scope (`s-maxage`, Next.js scanner, CDN APIs, class-based views) are written into README + spec. ([`README.md`](../../README.md); [`docs/spec.md`](../spec.md) § Boundaries / Out of Scope)
- Examples under `examples/pass/` and `examples/fail/` match the documented pass/fail story. ([`examples/`](../../examples/))

### Implementation vs V1 tasks

- Plan and todo mark Tasks 1–6 and V1 checkpoints complete. ([`docs/plan.md`](../plan.md), [`docs/todo.md`](../todo.md))
- Local verification on this checkout: **30 pytest tests passed**; `ruff check .` passed. (Observed 2026-12-13)

### Packaging skeleton

- Hatchling build backend; src layout; empty runtime `dependencies`; optional extras `django` and `dev`. ([`pyproject.toml`](../../pyproject.toml); Hatch docs: [`packages = ["src/..."]` collapses to import package](https://hatch.pypa.io/latest/config/build/))
- Fresh `python -m build` produced `cache_ceiling-0.1.0-py3-none-any.whl` and sdist; wheel contains `cache_ceiling/*.py`, console script, and `dist-info/licenses/LICENSE` with `License-Expression: MIT`. (Observed build output)
- MIT `LICENSE` file present; GitHub reports SPDX `MIT`. ([`LICENSE`](../../LICENSE); `gh api repos/py-waxy/cache-ceiling`)

### Testing (what exists)

- pytest configured via `[tool.pytest.ini_options]` with `testpaths = ["tests"]` and `pythonpath = [".", "src"]`. ([`pyproject.toml`](../../pyproject.toml); [pytest config docs](https://docs.pytest.org/en/stable/reference/customize.html))
- Django test setup: `tests/conftest.py` sets `DJANGO_SETTINGS_MODULE=tests.django_settings` and calls `django.setup()`; URLconf in `tests/urls.py`. ([`tests/conftest.py`](../../tests/conftest.py), [`tests/django_settings.py`](../../tests/django_settings.py))
- Spec-required cases are covered across `test_compare_*.py`, `test_decorator.py`, `test_export.py`, `test_cli.py` (pass/fail examples, shorter lifetime, multi-API, `null`, unknown path, empty `apis`, decorator headers, export resolver paths, CLI check/export). ([`docs/spec.md`](../spec.md) § Testing Strategy; `tests/`)
- Spec coverage target is qualitative (“compare, the decorator header, and export are covered by these cases”), not a percentage gate. ([`docs/spec.md`](../spec.md) § Testing Strategy)

### Lint / CI structure

- Ruff configured: `target-version = "py311"`, lint select `E`, `F`, `I`, `UP`. ([`pyproject.toml`](../../pyproject.toml); [Ruff configuration](https://docs.astral.sh/ruff/configuration/))
- CI workflow runs on `push` to `main` and all PRs; matrix Python `3.11` / `3.12` / `3.13` for tests; separate lint job runs `ruff check .` and `ruff format --check .`. ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); [GitHub Actions workflow syntax](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions))

### Decorator Cache-Control choice (intentional)

- Implementation sets the header string directly rather than Django’s `cache_control` / `never_cache` helpers. Django’s `never_cache` emits a richer policy (`max-age=0, no-cache, no-store, must-revalidate, private`). ([`src/cache_ceiling/django.py`](../../src/cache_ceiling/django.py); [Django view caching decorators](https://docs.djangoproject.com/en/stable/topics/http/decorators/#caching-decorators); [django.utils.cache](https://docs.djangoproject.com/en/stable/ref/utils/#django.utils.cache))
- Spec/README explicitly defer `s-maxage`, `private`, and `stale-while-revalidate`, and define V1 as `max-age` or `no-store`. That mismatch with Django’s richer helpers is **by contract**, not an accidental drift. ([`docs/spec.md`](../spec.md) § Out of Scope)

## Must lock before rollout

Status (2026-12-13): items 1–8 below were implemented in the follow-up lock-in pass (ruff Markdown exclude + `format src tests`, export `DJANGO_SETTINGS_MODULE` + exit `2`, packaging metadata while staying git-only, Django 4.2/5.2/6 CI matrix, exact CLI exit assertions, hatch single-sourced version, README library API, closed spec open questions).

Ordered by severity for a public cut. Each item is concrete to this repo’s current state.

### 1. Make the lint gate green (CI is red on `main`)

**Why:** GitHub Actions run `49167617471` (“Ship cache-ceiling V1…”) **failed** on the lint job. `ruff check .` passed; `ruff format --check .` failed because Ruff wants to reformat Python fenced blocks in `README.md` and `docs/spec.md` (collapse `def …:\n    ...` to `def …: ...`). Observed locally and in CI logs.

**Lock-in options (pick one and document it):**

1. Exclude Markdown from the formatter, which Ruff documents as supported:

   ```toml
   [tool.ruff]
   extend-exclude = ["*.md"]
   ```

   Source: [Ruff formatter — Markdown code formatting](https://docs.astral.sh/ruff/formatter/) (`extend-exclude = ["*.md"]`).
2. Or keep Markdown in scope and add `<!-- fmt:off -->` / `<!-- fmt:on -->` around pedagogical stubs, or rewrite stubs to the formatter’s preferred form.
3. Or narrow CI to `ruff format --check src tests` so docs stay human-shaped.

**Do not ship with a red CI badge.** The README badge points at this workflow. ([`README.md`](../../README.md); [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml))

### 2. Freeze the `export` settings contract and error shape

**Why:** Spec still lists an open question: require `DJANGO_SETTINGS_MODULE` vs `--settings`. Plan already decided “require `DJANGO_SETTINGS_MODULE`”. Code follows that decision, but the public README never states it. ([`docs/spec.md`](../spec.md) § Open Questions; [`docs/plan.md`](../plan.md) § Open Questions)

**Observed behavior:** With `DJANGO_SETTINGS_MODULE` unset, `cache-ceiling export` raises uncaught `django.core.exceptions.ImproperlyConfigured` and the process exits **1** with a traceback—not the documented CLI error style (stderr message, exit **2** used for missing Django import / `ExportError` / `ManifestError`). ([`src/cache_ceiling/cli.py`](../../src/cache_ceiling/cli.py); [`src/cache_ceiling/export.py`](../../src/cache_ceiling/export.py); Django requires settings via `DJANGO_SETTINGS_MODULE` or `settings.configure()` — [Django settings](https://docs.djangoproject.com/en/4.2/ref/settings/))

**Lock in before rollout:**

- Close the open question in `docs/spec.md`.
- Document in README: export needs Django configured (`DJANGO_SETTINGS_MODULE` pointing at the app settings / URLconf).
- Catch configuration failures in the CLI and return exit `2` with a one-line stderr message (same family as other invalid-input failures).
- Add a CLI test for that path.

### 3. Complete PyPI-facing project metadata (or deliberately stay git-only)

**Current state:**

- README install is `pip install git+https://github.com/py-waxy/cache-ceiling.git` (and editable `.[django]`). No PyPI install line. ([`README.md`](../../README.md))
- Package name `cache-ceiling` returned **404** from `https://pypi.org/pypi/cache-ceiling/json` (not published yet; name appears free as of research date).
- `pyproject.toml` has name, version `0.1.0`, description, `readme`, `license = "MIT"`, `requires-python`, scripts, extras—but **no** `authors`, `classifiers`, `[project.urls]`, or explicit `license-files`. Sibling public package `drf-field-cost` includes all of those. ([`pyproject.toml`](../../pyproject.toml); comparison: `/Users/gagemanning/Projects/active/drf-field-cost/pyproject.toml`)

**Primary-source expectation:** PyPA’s packaging tutorial’s sample metadata includes `authors`, `classifiers`, `license` / `license-files`, and `[project.urls]`. ([Writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/); [Packaging projects tutorial](https://packaging.python.org/en/latest/tutorials/packaging-projects/))

**Lock in before rollout:**

| Decision | Action |
| --- | --- |
| Stay git-only for v0.1 | Keep README install as-is; still add `authors` + `[project.urls]` so sdist/wheel metadata is complete when someone builds from git. |
| Publish to PyPI | Add metadata above; add `license-files = ["LICENSE"]` explicitly (PEP 639 / tutorial); decide Trusted Publishing or token upload; add a release workflow or documented manual `python -m build` + upload steps; switch README install to `pip install cache-ceiling` / `pip install "cache-ceiling[django]"`. |

Hatchling already embedded `LICENSE` in the wheel as `licenses/LICENSE` without an explicit `license-files` key in this build (hatchling 1.33.0). Still lock the field explicitly so metadata does not depend on backend defaults. ([PyPA license fields](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/); observed wheel listing)

### 4. Align the Django support claim with a CI matrix

**Why:** README badge and extras say Django **4.2+**. CI installs `.[dev]` (`django>=4.2`) with no pin, so runners resolve whatever is current (local venv had Django **6.1.4**). There is **no** matrix cell for Django 4.2 LTS. ([`README.md`](../../README.md); [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); [`pyproject.toml`](../../pyproject.toml))

Sibling `drf-field-cost` matrices Django 4.2 / 5.2 / 6.x alongside Python versions. ([`/Users/gagemanning/Projects/active/drf-field-cost/.github/workflows/ci.yml`](../../../drf-field-cost/.github/workflows/ci.yml))

**Lock in:** At minimum, one CI job on `Django==4.2.*` (oldest claimed support) plus one on a current supported Django. Fail closed if 4.2 breaks decorator/export.

### 5. Tighten CLI exit-code tests to the README table

**Why:** README defines exit `2` for missing/invalid/incomplete manifests. CLI `_cmd_check` returns `2` on `ManifestError` (verified for missing file and bad JSON). But `test_check_missing_file_exits_nonzero` only asserts `code != 0`, not `code == 2`. There is no CLI test for invalid JSON → `2`. ([`README.md`](../../README.md); [`src/cache_ceiling/cli.py`](../../src/cache_ceiling/cli.py); [`tests/test_cli.py`](../../tests/test_cli.py))

**Lock in:** Assert exact exit codes (`0`, `1`, `2`) for the documented cases so a regression that returns `1` for invalid input cannot greenwash.

### 6. Single-source the version and define the first public version policy

**Why:** Version is duplicated: `pyproject.toml` `version = "0.1.0"` and `src/cache_ceiling/__init__.py` `__version__ = "0.1.0"`. They can drift. ([`pyproject.toml`](../../pyproject.toml); [`src/cache_ceiling/__init__.py`](../../src/cache_ceiling/__init__.py))

PyPA documents static vs dynamic version fields and recommends a single source of truth when version appears in multiple places. ([Writing pyproject.toml — Static vs. dynamic metadata](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/))

**Lock in:**

- Choose hatch dynamic version from `__version__`, or generate `__version__` from the project table—not both hand-edited.
- Decide whether `0.1.0` is the first public tag, and whether GitHub Releases / tags are required before install instructions change.

### 7. Declare the stable public Python API surface

**Why:** README documents `from cache_ceiling import cache_ceiling` and the CLI. `__all__` also exports `Finding`, `ManifestError`, and `compare` (library API). Those names are useful and tested, but README does not mark them as supported. ([`src/cache_ceiling/__init__.py`](../../src/cache_ceiling/__init__.py); [`README.md`](../../README.md))

`cache_ceiling` is lazy-loaded via `__getattr__` so `import cache_ceiling` works without Django until the decorator is accessed—tested. ([`tests/test_decorator.py`](../../tests/test_decorator.py))

**Lock in:** Either document `compare` / `Finding` / `ManifestError` as supported, or move them out of `__all__` / treat them as private before strangers depend on them.

### 8. Close remaining V1 open questions in the contract docs

Still open or only partially decided:

| Question | Status | Lock-in |
| --- | --- | --- |
| `export` settings discovery | Plan decided env var; README/spec unresolved; CLI crashy | Item 2 above |
| Second example with two API routes | Spec asks if worth adding; behavior is tests-only today | Decide: add `examples/` fixture or mark “tests-only” in README |

([`docs/spec.md`](../spec.md) § Open Questions)

## Nice-to-have after first public cut

- **Coverage tooling:** Spec’s coverage target is case-based, not `%`. Adding `pytest-cov` + a floor is optional after the case list stays green.
- **Typed packaging:** No `py.typed`; sibling uses mypy in CI. Optional for a small CLI/library.
- **Ruff rule expansion:** Current select is minimal (`E`/`F`/`I`/`UP`). Broader selects can wait once format policy is stable.
- **Publish automation:** PyPA recommends Trusted Publishing for CI uploads ([packaging tutorial — Next steps](https://packaging.python.org/en/latest/tutorials/packaging-projects/)). Not needed for a git-only first cut.
- **CHANGELOG / GitHub topics:** Repo `topics` is empty; no changelog URL in metadata. (`gh api` observed `topics: []`)
- **Pin `hatchling>=1.26` (or `>=1.27`)** in `[build-system].requires` to match PyPA’s modern license-metadata guidance. ([Packaging projects tutorial](https://packaging.python.org/en/latest/tutorials/packaging-projects/))
- **sdist contents:** sdist includes `.github/`, `docs/`, and `tests/` (VCS-driven). Fine for open source; trim only if download size or accidental inclusion becomes an issue. ([Hatch VCS file selection](https://hatch.pypa.io/latest/config/build/))
- **Deferred product work** (do not block rollout if V1 contract holds): Next.js scanner, npm helper, CDN APIs, CBV/DRF mixin, richer Cache-Control. ([`docs/spec.md`](../spec.md) § Out of Scope)

## Risks if rolled out as-is

1. **CI badge lies / PRs blocked:** `main` lint fails on Markdown formatting; every PR that does not fix it fails the documented gate. (CI run `49167617471`)
2. **`export` looks broken to first-time Django users:** Missing settings → traceback exit 1 instead of documented exit-2 guidance; README omits the env requirement.
3. **Django 4.2 claim is untested in CI:** A 4.2-only regression in resolver/header behavior could ship unnoticed while 6.x stays green.
4. **Install story vs packaging story mismatch:** Hatchling wheel/sdist are release-ready enough to upload, but README still says git install and metadata lacks authors/URLs/classifiers expected on PyPI project pages.
5. **Exit-code contract soft under test:** Invalid input could regress from `2` to `1` without failing CI.
6. **Version / API drift:** Dual version fields and an undocumented library `__all__` make “what is stable in 0.1.0?” ambiguous for early adopters.
7. **Header semantics vs Django helpers:** Adopters who expect Django `never_cache` semantics may misread `Cache-Control: no-store` alone; mitigated if README/spec stay authoritative (already deferred richer directives).

## Sources

### First-party (this repo)

| Path | Used for |
| --- | --- |
| `README.md` | Public contract, install, exit codes, scope |
| `docs/spec.md` | Success criteria, testing strategy, open questions, deferred scope |
| `docs/plan.md` / `docs/todo.md` | Architecture decisions, task completion |
| `pyproject.toml` | Packaging, extras, pytest/ruff tool config |
| `.github/workflows/ci.yml` | CI jobs and matrix |
| `src/cache_ceiling/*` | Implemented CLI, compare, decorator, export |
| `tests/*` | What is actually asserted |
| `LICENSE` | MIT text |
| Observed: `pytest` (30 passed), `ruff check`, `ruff format --check`, `python -m build`, CLI probes | Current enforcement vs docs |

### Primary external docs

| URL | Used for |
| --- | --- |
| https://docs.astral.sh/ruff/configuration/ | Ruff project configuration |
| https://docs.astral.sh/ruff/formatter/ | Markdown formatting + `extend-exclude` |
| https://docs.pytest.org/en/stable/reference/customize.html | pytest `pyproject.toml` config |
| https://packaging.python.org/en/latest/guides/writing-pyproject-toml/ | Project metadata fields, license, dynamic version |
| https://packaging.python.org/en/latest/tutorials/packaging-projects/ | Authors/classifiers/urls, build/upload, Trusted Publishing pointer |
| https://hatch.pypa.io/latest/config/build/ | `packages = ["src/..."]`, VCS/sdist selection |
| https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions | Workflow/matrix semantics |
| https://docs.djangoproject.com/en/stable/topics/http/decorators/#caching-decorators | `cache_control` / `never_cache` |
| https://docs.djangoproject.com/en/stable/ref/utils/#django.utils.cache | `patch_cache_control`, never-cache header contents |
| https://docs.djangoproject.com/en/4.2/ref/settings/ | `DJANGO_SETTINGS_MODULE` requirement |

### Comparison only (not normative for this package)

| Path | Used for |
| --- | --- |
| `/Users/gagemanning/Projects/active/drf-field-cost/pyproject.toml` | Sibling metadata completeness |
| `/Users/gagemanning/Projects/active/drf-field-cost/.github/workflows/ci.yml` | Sibling Django×Python matrix pattern |

### Not fully verified from primary sources

- Exact GitHub Docs URL for “publish Python packages with Actions / Trusted Publishing” returned 404 for the path tried; Trusted Publishing is referenced from the PyPA packaging tutorial’s next steps instead.
- PyPA “single-sourcing package version” discussion page did not load here; guidance taken from the static-vs-dynamic section of the pyproject.toml guide.
- Whether the `cache-ceiling` PyPI name is permanently reservable (404 today only means unpublished).
- Org-level PyPI Trusted Publisher / API token readiness for `py-waxy` was not checked.
