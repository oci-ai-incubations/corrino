# Reproduce CI locally

Run the same checks CI runs on every PR. See `.claude/rules/ci.md` for which
jobs block vs. warn.

## Usage
```
/ci [check]
```

`check` is one of: `lint`, `format`, `license`, `tests`, `security`, `all`
(default).

## Commands

```bash
# Lint (CI: `ruff check .` + `ruff format --check .`)
ruff check .
ruff format --check .

# License headers (CI runs in warn-mode for now)
CHECK_LICENSE_HEADERS=warn python scripts/check_license_headers.py

# Unit tests with coverage (CI uses a Postgres service container)
source util_setup_local_env.sh <region>.local.env
coverage run --rcfile=pyproject.toml manage.py test --noinput
coverage report

# Security
ruff check --select S .
pip-audit -r requirements.txt

# Pre-commit (subset of the above, plus yaml/json/eof/whitespace)
pre-commit install                              # one-time
pre-commit run --all-files
```

## Common fixes

- `ruff check` complaint in code you didn't touch → narrow `# noqa: <RULE>`
  over loosening `pyproject.toml`.
- `ruff format` diff → run `ruff format .` to apply.
- License-header missing → add the two-line UPL header from
  `scripts/check_license_headers.py` (see `HEADER_LINES`).
- Postgres unreachable for tests → `docker-compose up -d` and confirm
  `POSTGRES_HOST/PORT/DB/USER/PASSWORD` env vars match.
