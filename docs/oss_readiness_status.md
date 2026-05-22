# OSS Readiness — Status

This document captures what shipped in the `oss-readiness` branch and what
the planned follow-up cleanup PRs need to address.

## Shipped in this PR

### OSS scaffolding
- **`README.md`** — replaces the previous stub. Quick-start, env-var matrix, layout, links to all conventions.
- **`CONTRIBUTING.md`** — OCA signoff workflow, PR steps, quick-start link.
- **`LICENSE.md`** — Oracle UPL 1.0 (matches cuopt-ev-routing-backend).
- **`SECURITY.md`** — Oracle responsible-disclosure boilerplate.
- **`VERSION`** — bumped to `v1.0.12` to match deployed control-plane image.

### Build tooling
- **`pyproject.toml`** — ruff lint config (conservative baseline: `E,F,W,I,UP`), coverage config (no fail-under yet — baseline first).
- **`requirements-dev.txt`** — ruff, coverage, pytest, pip-audit, pre-commit, jsonschema.
- **`.pre-commit-config.yaml`** — ruff hooks + license-header check + standard pre-commit-hooks.
- **`scripts/check_license_headers.py`** — Oracle UPL header verifier; supports `CHECK_LICENSE_HEADERS=warn` for the rollout window.

### CI
- **`.github/workflows/ci.yml`** — four jobs: lint, license-check (warn), unit-tests + coverage, security-scan (warn). Postgres 16 service container for Django tests.
- **`.github/workflows/build-push.yml`** — image to OCIR on push-to-main (`:<VERSION>` + `:<sha>`) and PRs (`:pr-<sha>` + `:<sha>`). Skips fork PRs (no secrets).
- **`.claude/rules/ci.md`** — what runs in CI, how to reproduce locally, baseline ignore rationale.
- **`.claude/commands/ci.md`** — `/ci` slash command for the common reproduction flow.

### Sample blueprints
- **`sample_blueprints/`** layout:
  - `service/llamastack.json` — CPU pod proxying OCI GenAI + DAC endpoints (tested working in Frankfurt)
  - `service/postgres.json` — backend service on native 5432/TCP
  - `service/vllm-qwen-h100.json` — Qwen3.5-122B on H100×8 (tested working in Frankfurt)
  - `shared_node_pool/cpu-shared-pool.json` — 2× E5.Flex 8/64 pool (tested working)
  - `agentic_starter_pack/` — three deployment-group variants (LangGraph, CrewAI, LangStack) all tested end-to-end
  - `deployment_group/{cuopt,vss,paas-rag,dox-pack,warehouse-pick-path}/` — placeholder dirs with `TODO.md` punch list

### Integration tests
- **`tests/integration/test_schema.py`** — offline. Runs on every `manage.py test` invocation. Validates every JSON in `sample_blueprints/` against `combined_schema.json` AND verifies every `${name.export}` reference resolves. Pass.
- **`tests/integration/test_validate.py`** — gated by `RUN_INTEGRATION_TESTS=1`. POSTs samples + crafted invalid recipes through `/validate/` of a running CP. Confirms validator rejections (cycles, missing deps, missing exports).
- **`tests/integration/_client.py`** — thin stdlib-only HTTP wrapper (no new runtime deps).

## Known issues — not fixed in this PR

These are pre-existing failures the user explicitly authorized deferring:

### Unit test failures (5 tests, all in api/control_plane/exporter/tests.py)

```
ERROR: api.json_schema.tests.tests.JsonSchemaTest.test_example_payload_validity
FAIL:  api.control_plane.exporter.tests.InternalDnsNameExporterTests.test_extract_invalid_service_type
FAIL:  api.control_plane.exporter.tests.InternalDnsNameExporterTests.test_extract_service_without_spec
FAIL:  api.control_plane.exporter.tests.InternalDnsNameExporterTests.test_extract_valid_service
FAIL:  api.control_plane.exporter.tests.ServiceUrlExporterTests.test_extract_load_balancer_without_external_ip
```

All five appear to expect older exporter behavior — `ExportingVariableError` no longer raised, or `get_service_status` mock no longer called. These predate this PR. **Follow-up:** investigate whether the exporter behavior changed or the tests drifted.

### Lint findings (run `ruff check .` to see)

The baseline `pyproject.toml` only enables `E,F,W,I,UP` and ignores several rules that would otherwise trip:

- `E501` (line length) — many lines >120; format-only PR will tighten.
- `F403/F405` — `from api.handlers import *` patterns; rewrite as explicit imports.
- `UP008` — `super(Class, self).__init__()` → `super().__init__()` mechanical.
- Per-file ignore for migrations + tests is in place.

A follow-up format-only PR can apply `ruff check --fix .` + `ruff format .` and then remove the corresponding ignores.

### License headers

Most existing Python files lack the Oracle UPL header. CI runs `check_license_headers.py` in **warn-mode** (`CHECK_LICENSE_HEADERS=warn`) so it surfaces the offenders but doesn't fail. **Follow-up:** sweep PR that prepends headers and flips CI to enforce-mode.

### Security scan

`ruff check --select S` and `pip-audit -r requirements.txt` both run with `continue-on-error: true`. Initial baseline run will surface findings (hardcoded credentials in `*.local.env` files, CVEs in older deps). **Follow-up:** audit each, fix or document an exception.

### Sample blueprints not yet extracted

The `cuopt`, `vss`, `paas_rag`, `dox_pack`, `warehouse_pick_path` packs from `ai-accelerator-tf/blueprint_files.tf` still need HCL → JSON translation with concrete substitutions. The placeholder directories + `sample_blueprints/TODO.md` document the punch list.

### Docker / local-dev quirks

- `docker-compose.yml` ships an older Postgres setting. The README documents
  the working flow but a future PR should verify a clean clone goes from
  `docker-compose up -d` → migrations → runserver without manual env tweaks.
- `Dockerfile` is at repo root; consider moving to `docker/` for clarity once
  the build-push workflow stabilises.

## Verification

| Task | Result |
| --- | --- |
| `tests/integration/test_schema.py` passes | ✅ (2 tests, ~0.8s, run on every unit-test invocation) |
| Full unit suite | ⚠ 369 pass, 5 pre-existing failures (see above) |
| `ruff check .` | will succeed once `pip install -r requirements-dev.txt`; baseline ignores accept current code |
| `ruff format --check .` | will report a diff (no format pass yet) — follow-up |
| `check_license_headers.py` (warn-mode) | exits 0, prints offender list to stderr |
| `pip-audit -r requirements.txt` | runs with `continue-on-error: true` |

## Follow-up PR plan

1. **lint-clean** — ✅ **done in #145.** Baseline `ruff check .` + `ruff format --check .` both clean under the conservative rule set in `pyproject.toml`. The `lint` CI job goes green from this PR onward.

2. **lint-widen** — next layer of ruff rules. Rolling them in one family per PR:

   | Rule family | Status | Notes |
   | --- | --- | --- |
   | `B` (bugbear) | ✅ done (#147) | 20 violations: 7 `B007` (unused loop vars, mechanically renamed to `_`) + 13 `B904` (raise without `from` inside except, added `from err`/`from e` to preserve traceback chain). |
   | `SIM` (simplify) | ✅ done (#148) | 25 violations: 6 auto-fixed (`SIM114` if-elif collapse), 14 manual mechanical (`SIM102/103/108/110/201/210/212/101/118`), 4 `# noqa: SIM103` on should-skip predicates (keep guards explicit), 1 `# noqa: SIM102` on comment-bearing nested guard, 5 `SIM112` (env-var lowercase contract) per-file-ignored in `pod_utilities/object_storage_utility.py`. |
   | `S` (bandit) | ✅ done (#149) | 19 violations: 10 `S307` (`eval()` for env-var bool parsing) replaced with a small `_env_bool` helper in `project/settings.py` and inlined string-match in `utils/utils_cmd.py` + `pod_utilities/object_storage_utility.py`; 5 `S105` false positives (field-name string literals containing "secret") `# noqa`'d; 1 `S324` `hashlib.md5(...)` (recipe content fingerprint) marked `usedforsecurity=False`; 1 `S113` `requests.put` got `timeout=30`; 1 `S112` try/except/continue now logs the suppressed exception; 1 `S310` `urllib.request.Request` in the integration HTTP client got `# noqa: S310` (only http(s) URLs reach it). Standalone `ruff check --select S .` step in CI removed — `S` is now in the main lint job. |
   | `E501` (line length) | ✅ done (#150) | 84 violations at the existing `line-length = 120`. ~67 broken naturally (f-string implicit concat, dict/tuple wrapping, comment hoisting); ~17 `# noqa: E501` for irreducible cases (Prometheus PromQL query, OpenAPI YAML examples in `api/drf/manifest.py` and `api/drf/secrets.py`, commented-out log formats in `gunicorn_conf.py`, k8s-API response shape comments). |
   | `F403`/`F405` (star imports) | ✅ done (#151) | 7 sites across 5 files; 201 F-codes → 0. Explicit names: 9 in cluster.py, 75 in manager.py (6 exceptions + 69 handler classes), 7 in sentinel.py, 10 in oci_dao.py, 7 in tests.py. |
   | `N` (pep8-naming) | ✅ done (#152) | 7 violations: 5 `N802` test names referencing k8s API fields (`tcpSocket`, `httpGet`) renamed to snake_case; 1 `N806` variable; 1 `N806` `User = get_user_model()` (Django idiom) noqa'd. |

3. **license-headers** — ✅ done (#153). 161 Python files prepended with Oracle UPL header. CI flipped from `CHECK_LICENSE_HEADERS=warn` to enforce mode.

4. **exporter-tests-fix** — ✅ done (#146). All 5 pre-existing failing tests fixed (class-level `_service_cache` cleared in setUp; `port_name` vs `name` field rename in payload example).

5. **blueprint-extraction** — ✅ done. All six terraform-source blueprints (`_cuopt_blueprint`, `_vss_poc_blueprint`, `_vss_small_blueprint`, `_vss_medium_blueprint`, `_warehouse_pick_path_small_blueprint`, `_paas_rag_small_blueprint`) extracted into concrete JSON under `sample_blueprints/deployment_group/<pack>/<size>.json`. `tests/integration/test_schema.py` validates each against `combined_schema.json` and confirms every `${name.export}` resolves. Frontend skins + auth-service blocks intentionally omitted (operator-supplied) — see `sample_blueprints/TODO.md` for the rationale.

6. **security-fixes** — ✅ done. `pip-audit` is blocking in CI; the 20 CVE baseline was fixed by upgrading Django, DRF, sqlparse, oci, cryptography, pyOpenSSL. Ruff `S` rules are enforced in the main lint job (#149). Full `bandit` (~70 rules vs ruff `S`'s ~25) runs at MEDIUM severity in CI's security-scan job (current baseline: 0 MEDIUM, 82 LOW). `gitleaks` scans the working tree for committed secrets on every PR and is wired as a pre-commit hook; doc/example placeholders are allowlisted in `.gitleaks.toml`.

7. **dev-quickstart-check** — ✅ done. Walked the README quick-start end-to-end:
   - `docker-compose up -d` substitutes env vars correctly; the postgres container starts and accepts connections.
   - `util_setup_local_env.sh` now validates the env-file argument (clear error + lists available files when missing), warns when `venv/bin/activate` doesn't exist, and uses `kubectl` directly (the previous `alias k=kubectl; k config use-context …` silently failed in non-interactive shells).
   - `./manage.py makemigrations --check`, `migrate --plan`, `create_superuser_if_needed`, `check`, and `spectacular` all run clean from a fresh `source util_setup_local_env.sh frankfurt.local.env` invocation.

8. **unit-test coverage** — ✅ done in #154/#155/#156/#157. Branch-aware coverage measurement enabled (`branch = true`), `fail_under = 77` locked in CI's `coverage report` invocation. Final state on main: **80% branch-aware coverage locally** (~77% in CI; gap is OCI/k8s-gated tests that skip when stub creds are in use). 944+ tests, all passing. Per-module gains documented in each PR.

9. **OKE deploy/undeploy validation** — ✅ done. End-to-end smoke tested on the Frankfurt OKE cluster (`context-cmfavy5sspa`) via `manage.py runserver` against a stale-but-functional local DB:
   - `sample_blueprints/service/postgres.json` — pod ready in ~120s, undeploy completed in ~30s.
   - `sample_blueprints/service/llamastack.json` — pod ready in ~150s serving `GET /v1/health 200` every 10s, undeploy completed cleanly.

## Production bugs noted during coverage work (not fixed in those PRs)

Subagents writing tests for previously-untested branches discovered the following. Each is filed as a `# TODO` in the relevant test. They should be addressed in dedicated bugfix PRs:

- `api/sdk/k8s_dao.py::get_service` returns `ret.items` on a singleton `V1Service` — `read_namespaced_service` returns a single object, not a list. Runtime `AttributeError` on every call.
- `api/sdk/oci_dao.py::OciComputeManagementDao.get_work_request` accesses `.data` on the *client* instead of a response — no actual API call made.
- `api/sdk/oci_dao.py::OciObjectStorageDao.is_bucket_accessible` calls `response.data` on something that's already `.data` — always returns False.
- `api/control_plane/validator/mig_validator.py` — `validate_mig_config` / `validate_mig_resource_request` KeyError on unsupported shapes (indexes `MIG_PROFILES[shape_name]` instead of `.get()`).
- `api/control_plane/validator/filesystem_validator.py::check_file_system_volume_size` — TypeError on `None`/str `volume_size` (function continues into `if volume_size == 0` after logging).
- `api/drf/secrets.py` — `SecretsViewSet` delete action is unreachable: `SecretOperationSerializer.type` is non-optional, but the JSON schema forbids `type` on delete.
- `api/control_plane/cluster.py::get_control_plane_response` (~L1423) — `.find(opc_request_id)` would AttributeError if a non-string `message` is ever passed.
- `api/control_plane/digest.py::get_tensor_parallel_size_from_env` — checks lowercase `"tensor_parallel_size"`; env vars are conventionally uppercase, so the upstream signal may never reach this code path.
