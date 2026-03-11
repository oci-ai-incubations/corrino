# Setup Local Environment

Derive and write `local.env` from the live cluster state. Run these steps in order:

## Step 1 — Get the current kubectl context
```bash
kubectl config get-contexts
```
Note the row marked with `*` — that is `KUBECTL_CONTEXT`.

## Step 2 — Pull cluster values from the configmap
```bash
kubectl get configmap corrino-configmap -o yaml
```
Extract all keys from `data:` — these are the authoritative values for OCI and cluster settings.

## Step 3 — Get local postgres credentials
```bash
docker inspect postgres_corrino --format '{{range .Config.Env}}{{println .}}{{end}}' | grep POSTGRES
```
The running container tells you the `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` that docker-compose was started with.

## Step 4 — Write local.env
Use `sydney.env` as the structural template. Populate values as follows:

| Variable | Source |
|---|---|
| `DEVELOPER_MODE`, `LOCAL_MODE` | Always `True` |
| `KUBECTL_CONTEXT` | Step 1 (current context) |
| `COMPARTMENT_ID`, `OKE_CLUSTER_ID`, `OKE_NODE_SUBNET_ID`, `REGION_NAME` | Step 2 configmap |
| `PUBLIC_ENDPOINT_BASE`, `INFERENCE_GATEWAY_BASE` | Step 2 configmap |
| `TENANCY_ID`, `TENANCY_NAMESPACE`, `IMAGE_REGISTRY_BASE_URI` | Step 2 configmap |
| `DJANGO_SECRET`, `DJANGO_ALLOWED_HOSTS` | Step 2 configmap (set ALLOWED_HOSTS to `127.0.0.1` locally) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://127.0.0.1` |
| `POSTGRES_HOST` | Always `127.0.0.1` (local docker-compose) |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Step 3 docker inspect |
| `PROMETHEUS_NAMESPACE` | Step 2 configmap |
| `DATA_SHARING_ENABLED`, `DATA_UPLOAD_PATH`, `DEPLOYMENT_UUID` | Step 2 configmap |
| `ADDON_GRAFANA_TOKEN`, `ADDON_GRAFANA_USER` | Step 2 configmap |
| `RECIPE_VALIDATION_ENABLED`, `RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED` | Step 2 configmap |
| `OCI_CLI_PROFILE` | `DEFAULT` |
| `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `DOCKER_EMAIL` | From existing `sydney.env` (user-specific) |
| `CP_BACKGROUND_PROCESSING_ENABLED` | `True` |

After writing the file, verify with:
```bash
source util_setup_local_env.sh
echo "Context: $KUBECTL_CONTEXT  Region: $REGION_NAME  Cluster: $OKE_CLUSTER_ID"
```
