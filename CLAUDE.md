# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Project Overview

**Corrino** is a Django REST Framework control plane for managing LLM deployments on Oracle Cloud Infrastructure (OCI) using OKE (Oracle Kubernetes Engine). It follows a Control Plane / Data Plane architecture where the CP handles REST API, Kubernetes orchestration, and recipe deployment, while the DP runs actual inference workloads in OKE clusters.

---

## Feature Workflow

For every feature: **(1)** checkout a new branch → **(2)** implement + write tests → **(3)** run tests locally until passing → **(4)** commit and push → **(5)** open a PR if one doesn't exist. See `.claude/rules/workflow.md` for the exact commands.

---

## Development Setup

### First-time setup

```bash
python3 -m venv venv
source util_setup_local_env.sh   # activates venv + loads local.env + switches kubectl context
pip3 install -r requirements.txt
```

`local.env` is derived from the live cluster — use `/setup-env` to generate it.

### Database (PostgreSQL via Docker)

```bash
docker-compose up -d             # start postgres — use stop/start, NOT down (down destroys the DB)
./manage.py makemigrations
./manage.py migrate
./manage.py dbshell              # psql shell
```

### Run Development Server

```bash
./manage.py runserver            # http://127.0.0.1:8000/
./manage.py createsuperuser
./manage.py drf_create_token <username>
```

---

## Testing

See `.claude/rules/testing.md` for mandatory conventions. Use `/test [target]` to run tests.

**Always** run `source util_setup_local_env.sh` before any test invocation — it loads env vars and switches the kubectl context. PostgreSQL must be running.

Tests are co-located with their modules:

| Module | Test Location |
|--------|--------------|
| Handlers | `api/handlers/tests/test_*.py` |
| Control plane | `api/control_plane/tests.py` |
| Validators | `api/control_plane/validator/tests.py` |
| Exporters | `api/control_plane/exporter/tests.py` |
| JSON schema | `api/json_schema/tests/tests.py` |
| Manifests | `api/manifests/tests/tests.py` |
| Models / API | `api/tests.py` |
| SDK | `api/sdk/tests.py` |
| Utils | `utils/tests.py` |

---

## Schema Generation

Use `/schema` or run directly:

```bash
source util_setup_local_env.sh && ./manage.py spectacular --color --file docs/api/openapi.yml
```

CI validates this on every push/PR to main.

---

## Architecture

### Key Directories

| Path | Purpose |
|------|---------|
| `project/` | Django project config (settings, urls, wsgi) |
| `api/control_plane/` | Core orchestration logic |
| `api/control_plane/exporter/` | Export variable definitions for deployment groups |
| `api/control_plane/cluster_interface/` | OCI resource management (instance pools, cluster networks) |
| `api/handlers/` | 40+ commission/decommission handlers |
| `api/drf/` | DRF ViewSets (REST API layer) |
| `api/models/` | Django ORM models |
| `api/json_schema/` | JSON schema definitions and examples |
| `api/manifests/` | Kubernetes manifest Jinja2/JSON templates |
| `api/sdk/` | OCI and Kubernetes client/DAO layer |
| `utils/` | Shared utilities (JSON, YAML, file, IP, time, perf) |
| `build/` | Docker build contexts for all containers |

### Software Design Pattern: Command Pattern

The system implements the **Command Design Pattern**. A submitted JSON recipe is parsed into a **Digest** (the command object) by `api/control_plane/digest.py`. The `ControlPlaneManager` in `api/control_plane/manager.py` then executes a sequence of **Handlers** against that Digest. Each handler receives the Digest, performs its action, and the manager advances to the next handler when the step succeeds.

The valid structure of input JSON is defined in **`api/json_schema/combined_schema.json`**. All recipes are validated against this schema before processing.

### recipe_mode and Handler Sequences

The `recipe_mode` field in a recipe determines which ordered list of handlers is executed. The mapping is defined in `manager.py` as `mode_steps_map`:

| `recipe_mode` | Commission Steps | Notes |
|---|---|---|
| `service` | node resources → storage → PVC → configmap → deployment → service → ingress → kong → monitoring | Long-running inference service |
| `job` | node resources → storage → PVC → configmap → job → monitor job → storage job → cleanup | Batch/training job; self-decommissions |
| `shared_node_pool` | shared pool → cluster network → instance pool → labeler → MIG → autoscaling | OCI instance pool + cluster network |
| `update` | node labeler → MIG config → decommission update | Rolling update mode |
| `team` | namespace → cohort → resource flavors → cluster queue → local queue → priority class | Kueue team/quota setup |

### Commission / Decommission Handler Pattern

Each handler (in `api/handlers/`) follows a strict lifecycle:

1. **Commission** — performs the action (create K8s/OCI resource)
2. **Poll** — checks until the resource is ready; moves to the next step on success
3. **Skip** — if the step is not needed for this recipe configuration (transient/optional)
4. **Fail** — if polling exhausts retries or a hard error occurs

Decommission steps mirror commission steps in reverse order and clean up resources. Handler names in `manager.py` are prefixed: `deploy_*` (commission), `monitor_*` (polling), `decommission_*`. Use `/new-handler <name>` to scaffold a new pair.

### Deployments vs. Deployment Groups

- **Single deployment** — one recipe JSON with `deployment_name`; processed as one Digest
- **Deployment group** — one recipe JSON with a `deployment_group` key containing multiple named sub-deployments; each sub-deployment is an independent Digest with its own handler sequence running concurrently

**Dependencies** are expressed as a simple DAG: each sub-deployment can declare a list of named sub-deployments that must reach `ACTIVE` before it starts.

**Variable passing** between sub-deployments uses the **Exporter** system (`api/control_plane/exporter/`). Built-in exporters: `ServiceUrlExporter`, `InternalDnsNameExporter`, `ServiceNameExporter`. Use `/new-exporter <type>` to add a new one.

### OCI Resource Management (Client / DAO)

In addition to Kubernetes resources, the control plane manages OCI infrastructure via a **client / DAO** layer:

- **`api/sdk/oci_client.py`** / **`api/sdk/oci_dao.py`** — OCI SDK singleton + DAO wrappers
- **`api/sdk/k8s_client.py`** / **`api/sdk/k8s_dao.py`** — Kubernetes equivalent

OCI resource logic lives in `api/control_plane/cluster_interface/` (`instance_pools.py`, `cluster_networks.py`, `instance_resources.py`), invoked by the `shared_node_pool` mode handlers.

### Control Plane Core (`api/control_plane/`)

- **`digest.py`** — Parses and validates JSON recipe specifications into DB records; the central command object
- **`cluster.py`** — Kubernetes cluster interface (~78KB); manages pods, node pools, services, ingress, storage
- **`manager.py`** — Defines all handler sequences per mode; drives the background state machine
- **`validator/`** — 29 validator modules (shape availability, resource quotas, config format, schema)
- **`configurations/`** — Hardware-specific node configuration templates (H100, H200, A100, MI300x, B200)

### Recipe System

The central concept is a **Recipe** — a JSON document validated against `api/json_schema/combined_schema.json`. Recipes are submitted to `/deploy/`, validated by `api/control_plane/validator/`, parsed into a `Digest` by `digest.py`, and then the `ControlPlaneManager` executes the handler sequence for the recipe's `recipe_mode`.

### Deployment State Machine

Deployments (`api/models/deployment.py`) transition through states: `DEPLOYING → ACTIVE → UNDEPLOYING → COMPLETED`, with failure/suspension/archival paths. Background processing in `manager.py` drives these transitions.

### REST API Structure

All routes under `/api/` (see `project/urls.py`). Key endpoint groups:
- `/deploy/`, `/undeploy/`, `/archive/` — lifecycle operations
- `/deployment/` — CRUD + status
- `/validate/` — recipe validation without deploying
- `/workspace/` — multi-tenant workspace management
- `/oci_shapes/`, `/oci_gpu_capacity/`, `/oci_compartments/` — OCI cloud introspection
- `/pod_logs/<ns>/<pod>/`, `/pod_events/<ns>/<pod>/` — Kubernetes observability
- `/metrics/` — Prometheus endpoint
- `/schema/`, `/swagger-ui/` — API docs

### OpenAPI / drf-spectacular

All ViewSets use `@extend_schema` decorators. See `.claude/rules/api.md` for conventions. Reference implementation: `api/drf/secrets.py`.

---

## Key Settings & Environment Variables

Defined in `project/settings.py`, loaded from env:

| Variable | Purpose |
|----------|---------|
| `DEVELOPER_MODE` | Enables debug + file logging; uses `load_kube_config()` instead of in-cluster |
| `LOCAL_MODE` | Local development flag |
| `POSTGRES_HOST/PORT/DB/USER/PASSWORD` | Database connection |
| `TENANCY_ID`, `COMPARTMENT_ID` | OCI tenancy/compartment |
| `OKE_CLUSTER_ID` | Target Kubernetes cluster |
| `REGION_NAME` | OCI region |
| `IMAGE_REGISTRY_BASE_URI` | OCIR container registry base |
| `RECIPE_VALIDATION_ENABLED` | Toggle recipe validation |
| `CP_BACKGROUND_PROCESSING_ENABLED` | Toggle background state machine |
| `DATA_SHARING_ENABLED` | Toggle telemetry collection |
| `DJANGO_SECRET` | Django secret key |

---

## Production

```bash
./gunicorn.sh   # or: gunicorn --bind 0.0.0.0:5000 --timeout 0 --config python:gunicorn_conf project.wsgi:application
```

Container is built from `Dockerfile` (Oracle Linux 8, Python 3.11, port 5000). Utility containers live under `build/`.
