# CI Rules

## What runs on PR / push

`.github/workflows/ci.yml` runs four jobs in parallel on every pull request and on
pushes to `main`:

| Job | What it checks | Fails the build? |
| --- | --- | --- |
| `lint` | `ruff check .` + `ruff format --check .` | Yes |
| `license-check` | `scripts/check_license_headers.py` (warn-mode) | **No (warn)** — existing code is missing headers; the script prints offenders. Flip to enforce-mode by removing `CHECK_LICENSE_HEADERS=warn` once the cleanup PR lands. |
| `unit-tests` | `./manage.py test` against a Postgres 16 service container, wrapped by `coverage` | Yes (test failures) |
| `security-scan` | `pip-audit -r requirements.txt` (**blocking**) plus `ruff check --select S .` (informational only — printed but not blocking) | Yes — pip-audit must pass. If a CVE is unavoidable for a pinned dep, add `--ignore-vuln <id>` to the pip-audit call. Bandit-style `S*` rules are staged for a follow-up to be enabled in `pyproject.toml`. |

`.github/workflows/build-push.yml` is gated on CI completion via
`workflow_run`. It only fires when the CI workflow concludes `success` for
the same commit, so a red `lint` / `unit-tests` / `license-check` /
`security-scan` keeps an image from going to OCIR. Pushes on `main` publish
`:<VERSION>` and `:<sha>`. Pushes on PRs (from this repo) publish `:pr-<sha>`
and `:<sha>` so a tag can be pinned for review-time testing on a live
cluster. Fork PRs are skipped (no secrets). `workflow_dispatch` is an
emergency-only manual override that bypasses the gate.

## Reproducing CI locally

```bash
# lint (matches CI exactly)
ruff check .
ruff format --check .

# license check (warn-mode — same as CI)
CHECK_LICENSE_HEADERS=warn python scripts/check_license_headers.py

# tests with coverage
docker-compose up -d                            # local Postgres
source util_setup_local_env.sh <region>.local.env
coverage run --rcfile=pyproject.toml manage.py test --noinput
coverage report

# security
ruff check --select S .
pip-audit -r requirements.txt

# pre-commit (runs the subset CI cares about + a few hooks)
pre-commit install                              # one-time
pre-commit run --all-files
```

## When a CI job fails

- **`lint`** — run `ruff check --fix .` and `ruff format .`. If the issue is
  in code you didn't touch, prefer narrow `# noqa: <RULE>` over widening
  ignores in `pyproject.toml` (see [`tool.ruff.lint.per-file-ignores`]).
- **`license-check`** — add the two-line UPL header to the named files. The
  expected text is in `scripts/check_license_headers.py`.
- **`unit-tests`** — reproduce locally with the same Postgres + env vars CI
  uses (see the `env:` block in `ci.yml`). Postgres must be reachable on
  `127.0.0.1:5432` with the same creds.
- **`security-scan`** — `ruff check --select S` flags shell injection / hardcoded
  passwords / unsafe yaml; `pip-audit` reports CVEs in `requirements.txt`. The
  job is allowed to be red while we work through baseline; if your PR
  *introduces* a new finding, fix it before merging.

## Adding a new check

1. Add the runner command to `.github/workflows/ci.yml`.
2. Document the local reproduction here.
3. If the check is non-blocking in the first roll-out, use
   `continue-on-error: true` and label it clearly in this file.
4. If a follow-up PR exists to fix the baseline, link the issue number in the
   workflow comment so the temporary tolerance has a known end date.

## Linting baseline

The first roll-out of ruff selects only `E,F,W,I,UP` and ignores `E501,E402,
E741,F403,F405,UP008`. Each ignore corresponds to an existing pattern in the
codebase:

- `E501` — line length: enabling it would touch ~hundreds of lines; do a
  format-only PR first.
- `E402` — Django settings need imports interleaved with module setup.
- `E741` — `l`, `I`, `O` show up in lambdas / config; rename in a sweep PR.
- `F403/F405` — `from api.handlers import *` style; replace with explicit
  imports in a cleanup PR.
- `UP008` — `super(Class, self).__init__()` → `super().__init__()` mechanical
  swap; do a format-only PR first.

Subsequent PRs can add `S` (bandit), `B` (bugbear), `SIM` (simplify),
`N` (naming) as the codebase tolerates them. Update this list when you do.
