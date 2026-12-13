# Tasks: cache-ceiling V1

Source: [plan.md](plan.md) and [spec.md](spec.md)

Definition of done for every task: acceptance criteria below, tests that fail without the change and pass with it, `pytest` green, `ruff check .` and `ruff format --check .` clean, no extra public API beyond that task.

## Task 1: Package skeleton and a passing check

**Description:** Create the installable package and a compare function that reads the API and web manifest shapes from the README. The passing example produces no findings.

**Acceptance criteria:**
- [x] `pip install -e ".[dev]"` works and `import cache_ceiling` succeeds
- [x] Comparing `examples/pass/` yields no findings
- [x] A page at `30` seconds against a ceiling of `60` yields no findings
- [x] An API route that no page lists yields no findings

**Verification:**
- [x] Tests pass: `pytest tests/test_compare_pass.py`
- [x] Build succeeds: `pip install -e ".[dev]"`
- [x] Manual check: compare does not import Django

**Dependencies:** None

**Files likely touched:**
- `pyproject.toml`
- `src/cache_ceiling/__init__.py`
- `src/cache_ceiling/compare.py`
- `tests/test_compare_pass.py`

**Estimated scope:** Medium: 3-5 files

## Task 2: Fail when the page or the CDN is over the ceiling

**Description:** A `revalidate_seconds` or `shared_seconds` above the API ceiling becomes a finding. The failing example names the page, the API path, and both numbers.

**Acceptance criteria:**
- [x] `examples/fail/` yields a finding with `/products/[slug]`, `/api/products/{slug}/`, `3600`, and `60`
- [x] `shared_seconds` above the ceiling yields a finding when `revalidate_seconds` is within the ceiling
- [x] A page lifetime of `0` yields no finding

**Verification:**
- [x] Tests pass: `pytest tests/test_compare_fail.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: the finding text can be printed as the README report

**Dependencies:** Task 1

**Files likely touched:**
- `src/cache_ceiling/compare.py`
- `src/cache_ceiling/report.py`
- `tests/test_compare_fail.py`
- `examples/fail/api-ceilings.json`
- `examples/fail/web-ceilings.json`

**Estimated scope:** Medium: 3-5 files

## Task 3: Several API paths, null, and incomplete declarations

**Description:** A page is held to the shortest ceiling it lists. `null` fails against a finite ceiling. Missing paths and empty `apis` lists fail. Bad JSON fails before a result is treated as success.

**Acceptance criteria:**
- [x] Two API paths hold the page to the smaller ceiling, and each exceeded path is named
- [x] `revalidate_seconds: null` and `shared_seconds: null` each fail against a finite ceiling, including `0`
- [x] An API path absent from the API manifest fails, and an empty `apis` list fails
- [x] A negative number or a missing required key raises a manifest error, not an empty success

**Verification:**
- [x] Tests pass: `pytest tests/test_compare_edges.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: an unused API route still produces no finding

**Dependencies:** Task 2

**Files likely touched:**
- `src/cache_ceiling/compare.py`
- `tests/test_compare_edges.py`

**Estimated scope:** Medium: 3-5 files

## Checkpoint: After Tasks 1-3

- [x] `pytest` passes
- [x] Pass, fail, shorter-than-ceiling, `null`, and unknown-path cases are covered
- [x] Review with human before the Django export

## Task 4: Decorator sets Cache-Control and registers the view

**Description:** `@cache_ceiling(seconds)` wraps a function view, remembers it, and sets the response header. `0` sends `no-store`. Any other non-negative integer sends `public, max-age`.

**Acceptance criteria:**
- [x] A decorated view responds with `Cache-Control: public, max-age=60` when called with `60`
- [x] `@cache_ceiling(0)` responds with `Cache-Control: no-store`
- [x] A negative or non-integer argument raises when the view is decorated
- [x] The view's return value is otherwise unchanged

**Verification:**
- [x] Tests pass: `pytest tests/test_decorator.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: the package imports without Django until the decorator is used, or the django extra is what provides it. Pick one and test that import path.

**Dependencies:** Task 1

**Files likely touched:**
- `src/cache_ceiling/django.py`
- `tests/test_decorator.py`
- `tests/django_settings.py`
- `pyproject.toml`

**Estimated scope:** Medium: 3-5 files

## Task 5: Export writes resolver paths for registered views

**Description:** Export asks Django for the path of each registered view and writes the API manifest. A registered view with no route is an error. Undecorated routes are absent.

**Acceptance criteria:**
- [x] A decorated view included in the URLconf exports `path` and `ceiling_seconds`
- [x] The path string matches Django's route, including a `{slug}` converter
- [x] A decorated view that is not routed raises
- [x] An undecorated routed view is omitted

**Verification:**
- [x] Tests pass: `pytest tests/test_export.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: the written JSON is accepted by compare from Task 1

**Dependencies:** Task 4

**Files likely touched:**
- `src/cache_ceiling/export.py`
- `src/cache_ceiling/django.py`
- `tests/test_export.py`
- `tests/urls.py`

**Estimated scope:** Medium: 3-5 files

## Checkpoint: After Tasks 4-5

- [x] `pytest` passes
- [x] Header and export path are covered
- [x] Review with human before the CLI

## Task 6: CLI matches the README

**Description:** `cache-ceiling check` exits `0` or `1` from compare findings and prints the text report. `cache-ceiling export` writes the API manifest. Invalid input exits with an error and is not a passed check.

**Acceptance criteria:**
- [x] `cache-ceiling check` on `examples/fail/` exits `1` and prints the page, the API path, `3600`, and `60`
- [x] `cache-ceiling check` on `examples/pass/` exits `0`
- [x] A missing file exits non-zero and does not print a success result
- [x] `cache-ceiling export --output` writes the manifest from Task 5

**Verification:**
- [x] Tests pass: `pytest tests/test_cli.py`
- [x] Build succeeds: `pytest` and `ruff check .`
- [x] Manual check: README commands match the script entry points

**Dependencies:** Tasks 3 and 5

**Files likely touched:**
- `src/cache_ceiling/cli.py`
- `pyproject.toml`
- `tests/test_cli.py`
- `README.md`

**Estimated scope:** Medium: 3-5 files

## Checkpoint: V1 complete

- [x] Every success criterion in [spec.md](spec.md) has a test
- [x] `pytest` and `ruff check .` pass
- [x] README decorator, export, and check examples match the code
- [x] Review with human before any deferred work (Next.js scanner, npm package, CDN APIs)
