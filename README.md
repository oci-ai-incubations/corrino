# Corrino — AI Blueprints Control Plane

Corrino is the control plane for [OCI AI Blueprints](https://github.com/oracle-quickstart/oci-ai-blueprints):
a Django REST Framework service that turns a single JSON recipe into a complete
LLM deployment on Oracle Kubernetes Engine (OKE). It validates the recipe,
provisions OCI infrastructure (shared node pools, instance pools, cluster
networks), renders the Kubernetes manifests, and drives the commission /
decommission state machine through 40+ handlers.

```
recipe.json ──▶ /deploy/ ──▶ Digest ──▶ ControlPlaneManager ──▶ Handlers ──▶ OKE + OCI
                              │
                              ├─ Schema + business-rule validation
                              ├─ Variable substitution + exports
                              └─ Per-mode handler sequences:
                                   service │ job │ shared_node_pool │ update │ team
```

## Repository layout

| Path | What lives here |
| --- | --- |
| `api/` | Django app — control plane, handlers, manifests, models, DRF viewsets |
| `api/control_plane/` | `digest.py`, `manager.py`, validators, exporters, cluster + recipe logic |
| `api/handlers/` | 40+ commission/decommission handlers (one pair per K8s/OCI resource) |
| `api/manifests/templates/` | Jinja2/Django K8s YAML templates rendered per deployment |
| `api/json_schema/` | The canonical `combined_schema.json` plus generated examples |
| `project/` | Django project config (`settings.py`, `urls.py`, `wsgi.py`) |
| `sample_blueprints/` | Concrete, ready-to-submit `recipe.json` files for common stacks |
| `tests/integration/` | End-to-end deploy tests against a running CP |
| `utils/` | Shared utilities (json, yaml, logging dedupe, cmd, perf) |
| `build/` | Docker build contexts for utility containers |
| `.github/workflows/` | CI pipelines |
| `.claude/rules/`, `.claude/skills/` | Project rules + skills for Claude Code |

## Quick start

### Local development

```bash
# 1. Database (do NOT use `docker-compose down`; that drops the volume)
docker-compose up -d

# 2. Environment — point at the OKE you want to drive
source util_setup_local_env.sh <region>.local.env   # e.g. frankfurt.local.env

# 3. Python deps (first time)
pip3 install -r requirements.txt
pip3 install -r requirements-dev.txt                # tests + lint + coverage

# 4. Migrations + bootstrap superuser
./manage.py makemigrations
./manage.py migrate
./manage.py create_superuser_if_needed

# 5. Run the server
./manage.py runserver                               # → http://127.0.0.1:8000/
```

### Required environment variables

Mirror what the deployed control plane gets from `configmap/corrino-configmap`:

| Variable | Example | Purpose |
| --- | --- | --- |
| `DEVELOPER_MODE` | `True` | Verbose logging + `load_kube_config()` instead of in-cluster |
| `LOCAL_MODE` | `True` | Local-development flag |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `127.0.0.1` / `5432` | Local Postgres via docker-compose |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | per docker-compose | Local Postgres creds |
| `DJANGO_SECRET` | random 32-char string | Django's `SECRET_KEY` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | DRF CORS allowlist |
| `OKE_CLUSTER_ID` | `ocid1.cluster.oc1...` | Target OKE cluster |
| `TENANCY_ID`, `COMPARTMENT_ID` | `ocid1.tenancy/compartment.oc1...` | OCI tenancy + compartment |
| `REGION_NAME` | `eu-frankfurt-1` | OCI region for the cluster |
| `IMAGE_REGISTRY_BASE_URI` | `iad.ocir.io/<ns>/corrino-devops-repository` | Pulls for managed images |
| `KUBECTL_CONTEXT` | `context-xxxxx` | kubectl context to switch to |
| `RECIPE_VALIDATION_ENABLED` | `True` | Toggle recipe-level validation |
| `CP_BACKGROUND_PROCESSING_ENABLED` | `True` | Toggle the bg state-machine daemons |
| `DATA_SHARING_ENABLED` | `False` | Telemetry collection toggle |

Each `*.local.env` script in the repo populates these for a specific region;
`util_setup_local_env.sh` `source`s them, activates the venv, and switches
kubectl context in one go.

## Testing

```bash
./manage.py test                                          # all unit tests
./manage.py test api.manifests.tests                      # one module
RUN_INTEGRATION_TESTS=1 ./manage.py test tests.integration  # integration tests
coverage run --source='api,utils,project' manage.py test  # coverage run
coverage report -m                                        # show missing lines
```

See `.claude/rules/testing.md` for conventions (test-class choice, logger
preamble, mocking patterns).

## Linting + formatting

```bash
ruff check .
ruff format --check .
pre-commit run --all-files
```

Install hooks once after cloning:

```bash
pip install pre-commit
pre-commit install
```

## Submitting a recipe

```bash
TOKEN=$(./manage.py drf_create_token <username> | awk '{print $NF}')
curl -X POST http://127.0.0.1:8000/deployment/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  --data @sample_blueprints/service/vllm-qwen-h100.json
```

See `sample_blueprints/` for working recipes per pack (cuopt, vss, paas_rag,
dox, warehouse-pick-path, agent-factory).

## Architecture

| Concept | One-liner |
| --- | --- |
| **Recipe** | JSON document validated against `api/json_schema/combined_schema.json`. |
| **Digest** | The command-pattern object built from a recipe. |
| **Handler** | Per-resource commission/poll/skip/fail unit (e.g. `deploy_recipe_service`). |
| **Manager** | Ordered handler sequences per `recipe_mode` (`service` / `job` / `shared_node_pool` / `update` / `team`). |
| **Deployment group** | Multi-Digest with a DAG of `depends_on` + variable passing via `Exporters`. |
| **Exporter** | Surfaces a value from a completed sub-deployment for siblings to consume (`internal_dns_name`, `service_url`, `service_name`). |

Full reference: [`docs/architecture.md`](docs/architecture.md).

Detailed conventions live in `.claude/rules/`:

- [`api.md`](.claude/rules/api.md) — DRF + handler lifecycle + exporters
- [`recipes.md`](.claude/rules/recipes.md) — deployment_group + probe + service-port wiring
- [`testing.md`](.claude/rules/testing.md) — test-class + mocking + logger conventions
- [`workflow.md`](.claude/rules/workflow.md) — branch → test → commit → push → PR
- [`ci.md`](.claude/rules/ci.md) — what runs in CI and how to reproduce locally

## Further reading

- [`docs/`](docs/) — long-form documentation index
  - [`docs/getting-started.md`](docs/getting-started.md) — environment + bootstrap walkthrough
  - [`docs/architecture.md`](docs/architecture.md) — control-plane specification
  - [`docs/openapi-schema.md`](docs/openapi-schema.md) — drf-spectacular usage
  - [`docs/api/openapi.yml`](docs/api/openapi.yml) — generated OpenAPI 3.0 spec

## Production

```bash
./gunicorn.sh    # or: gunicorn --bind 0.0.0.0:5000 --config python:gunicorn_conf project.wsgi:application
```

The production image is built from `Dockerfile` and published on every push to
`main` by `.github/workflows/build-push.yml`.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) — Oracle Contributor Agreement (OCA)
signoff required.

## Security

Do **not** open GitHub Issues for security vulnerabilities. See
[SECURITY.md](./SECURITY.md) for Oracle's responsible-disclosure process.

## License

Copyright © 2026, Oracle and/or its affiliates.

Released under the Universal Permissive License v 1.0 (UPL). See
[LICENSE.md](./LICENSE.md) for the full text or the short reference at
<https://oss.oracle.com/licenses/upl>.
