# Recipe and Deployment-Group Rules

## Validating a recipe locally before submitting to `/deploy/`

`api/json_schema/combined_schema.json` has a top-level `oneOf` that requires
`blueprint_category`, but **real `/deploy/` payloads with a `deployment_group`
key don't need it**: `ApiContractValidator.validate_recipe()` routes those
through `DeploymentGroupValidator`, which validates each sub-deployment's
`recipe` against `$defs.recipe_payload` and skips the top-level `oneOf`.

To validate a `deployment_group` recipe the way the server will:

```python
import json, jsonschema
combined = json.load(open('api/json_schema/combined_schema.json'))
recipe   = json.load(open('feddy_demo/recipe.json'))

rp = combined['$defs']['recipe_payload']
payload_schema = {
    'type': 'object',
    'properties': rp['properties'],
    'required': rp.get('required', []),
    'additionalProperties': False,
}
# 1) every sub-recipe must satisfy the payload schema
for d in recipe['deployment_group']['deployments']:
    jsonschema.validate(d['recipe'], payload_schema)

# 2) the deployment_group block itself must satisfy properties.deployment_group
dg = {'$defs': combined['$defs'], **combined['properties']['deployment_group']}
jsonschema.validate(recipe['deployment_group'], dg)
```

Do **not** validate against the full `combined_schema.json` for
`deployment_group` payloads — it will reject for missing `blueprint_category`
even though `/deploy/` will accept it.

## Variable substitution inside `recipe_configmaps`

`Digest._resolve_placeholders_recursive` hard-codes
`skip_keys = {'recipe_configmaps'}`. `${name.export}` placeholders inside
configmap `data` will **not** be resolved — they reach the container as
literal strings.

If a configmap file needs an upstream's `internal_dns_name`, put the
placeholder in `recipe_container_env` (which IS resolved) and expand it at
container start. ConfigMap mounts are read-only, so copy first:

```json
"recipe_container_command": ["/bin/sh", "-c"],
"recipe_container_command_args": [
  "mkdir -p /tmp/cfg && sed -e \"s|__UPSTREAM__|${UPSTREAM_HOST}|g\" /etc/cfg-tmpl/file.yml > /tmp/cfg/file.yml && exec /usr/local/bin/myserver --config /tmp/cfg/file.yml"
],
"recipe_container_env": [
  { "key": "UPSTREAM_HOST", "value": "${other-sub.internal_dns_name}" }
]
```

## Cross-sub-deployment wiring

Every value a sibling reads via `${name.export}` must be in that
sibling's `exports` array. Valid export types (from the schema):
`service_url`, `internal_dns_name`, `service_name`. Anything else is
rejected by `DeploymentGroupValidator.check_exports_declared`.

## Service port mapping (backend services)

By default, Corrino's `recipe_service_template.yaml` exposes a
service on **port 80** that proxies to `recipe_container_port`. That's
fine for HTTP services reached through the nginx ingress, but **wrong
for backend services that siblings reach by protocol-native port**:

- a sibling connecting to `postgres://db.svc:5432` expects port 5432 on
  the service, but it's only on 80
- same for Redis (6379), ClickHouse (8123), MinIO (9000)

Set `recipe_host_port` equal to `recipe_container_port` for any backend
service that exposes a non-HTTP protocol. The template adds a second
port entry mapping `host_port → container_port` so the protocol-native
port shows up on the ClusterIP service. Pattern from existing examples
(`elasticsearch`, `neo4j` in `blueprint_files.tf`):

```json
"recipe_container_port": "5432",
"recipe_host_port": "5432",
"recipe_disable_ingress": true
```

`recipe_disable_ingress` also matters for internal-only services so
Corrino doesn't try to attach a public ingress to them.

## Probe scheme

`recipe_*_probe_params.scheme` honors `"HTTP" | "HTTPS" | "TCP"`. TCP
renders as `tcpSocket:`; HTTP/HTTPS as `httpGet:` with the chosen scheme.
For Postgres / Redis / any pure-TCP service, use `scheme: "TCP"` and
omit `endpoint_path`.
