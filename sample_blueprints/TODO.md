# Sample Blueprints — Extraction Punch List

These are the blueprints from `ai-accelerator-tf/blueprint_files.tf` that have
**not yet** been extracted into concrete `recipe.json` files under
`sample_blueprints/deployment_group/`. The terraform source uses `jsonencode()`
over HCL maps that reference per-pack `var.*` and `local.*` placeholders;
extraction means resolving those into concrete defaults and saving the JSON.

## Per-blueprint state

| Blueprint | TF source line | Sub-deployments | Status |
| --- | --- | --- | --- |
| `_cuopt_blueprint` | `blueprint_files.tf:94` | llamastack + cuopt + cuopt-backend + frontend skins + optional auth-service | TODO |
| `_vss_poc_blueprint` | `blueprint_files.tf:195` | llamastack + elasticsearch + neo4j + embedding + rerank + riva + nim-llm + vss | TODO |
| `_vss_small_blueprint` | `blueprint_files.tf:608` | same shape as poc, larger flex sizes | TODO |
| `_vss_medium_blueprint` | `blueprint_files.tf:1014` | same shape as poc, larger flex sizes | TODO |
| `_warehouse_pick_path_small_blueprint` | `blueprint_files.tf:1503` | wpp-backend + frontend skins | TODO |
| `_paas_rag_small_blueprint` | `blueprint_files.tf:1582` | llamastack + frontend skins | TODO |

## Substitution defaults to use

When extracting, resolve the terraform placeholders with these concrete
values (mirroring what's worked in our staging tenancy / Frankfurt OKE):

| Terraform placeholder | Concrete value |
| --- | --- |
| `var.compartment_ocid` | `REPLACE_WITH_YOUR_COMPARTMENT_OCID` |
| `var.region` | `eu-frankfurt-1` |
| `var.genai_region` | `us-chicago-1` |
| `var.starter_pack_size` | `"small"` (use the `small` branch of any ternaries) |
| `local.starter_pack_config.worker_node_shape` | `BM.GPU.H100.8` |
| `local.starter_pack_config.cpu_worker_node_pool_instance_shape.instanceShape` | `VM.Standard.E5.Flex` |
| `local.starter_pack_config.control_plane_node_pool_instance_shape.instanceShape` | `VM.Standard.E5.Flex` |
| `local.starter_pack_config.cpu_worker_node_pool_size` | `2` |
| `local.backend_ingress_annotations_corrino` | `[]` (empty — simplify) |
| `local.ngc_secrets.docker_secret_name` | `ngc-secret` |
| `local.ngc_secrets.nvidia_api_key_envvar_name` | `NGC_API_KEY` |
| `local.ngc_secrets.nvidia_api_key_secret_name` | `ngc-api-secret` |
| `local.ngc_secrets.nvidia_api_key_secret_key` | `NGC_API_KEY` |
| `var.enable_auth_service` | `false` (skip the auth-service `depends_on`) |
| `var.db_username` / `var.db_password` | `REPLACE_WITH_DB_*` |
| `var.use_custom_dns` | `false` (omit `service_endpoint_domain`) |
| `local.public_endpoint.starter_pack` | (omit; only relevant when use_custom_dns) |
| `local.deploy_app_vss` | `false` (skip FSS mounts) |
| `local.oracle26ai_high_connection_string` | `REPLACE_WITH_ORACLE_26AI_DSN` |
| `local._cuopt_frontend_deployments` / `local._wpp_frontend_deployments` / `local._paas_rag_frontend_deployments` | `[]` — extract one frontend block separately if needed |
| `local.auth_service_recipe` | `[]` (skip) |

## Recommended extraction workflow

1. Replace `local.<x>` with the concrete value above (search/replace at the
   level of each `jsonencode({...})` block).
2. Replace `${var.X}` with the concrete value.
3. Convert HCL to JSON: `=` → `:`, drop trailing commas, quote keys.
4. Save as `sample_blueprints/deployment_group/<pack>/<size>.json`.
5. Validate with the same script that runs in `tests/integration/`:

   ```bash
   python -m tests.integration.tools validate_recipe \
     sample_blueprints/deployment_group/<pack>/<size>.json
   ```

6. POST to a local Corrino server and watch the sub-deployments come up.

## Why this was skipped in the OSS-readiness PR

Faithful extraction of all six blueprints requires careful HCL → JSON
translation plus per-pack testing on a real OKE cluster. Doing it in this PR
would have buried the rest of the scaffolding (CI, OSS files, integration
harness). Splitting it out keeps each PR reviewable. The agent-factory
blueprints in `sample_blueprints/agentic_starter_pack/` already exercise
all the deployment_group features (dependencies, exporters, configmaps,
host_port, probe schemes) so the integration tests cover the surface today.
