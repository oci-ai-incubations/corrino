# Sample Blueprints

Working `recipe.json` documents you can POST directly to `/deployment/` to
verify the control plane end-to-end. Each file is grouped by `recipe_mode`.

## Layout

```
sample_blueprints/
├── service/                    # recipe_mode: service (single deployment)
│   ├── llamastack.json         # CPU pod proxying OCI GenAI + DAC endpoints
│   ├── postgres.json           # Backend service exposing native 5432/TCP
│   └── vllm-qwen-h100.json     # GPU pod serving Qwen3.5-122B on H100 x8
│
├── shared_node_pool/           # recipe_mode: shared_node_pool
│   └── cpu-shared-pool.json    # 2x VM.Standard.E5.Flex 8/64 pool
│
├── agentic_starter_pack/       # full deployment_group recipes for the agent demo
│   ├── recipe.json             # LangGraph + vLLM + Langfuse v3 + Traefik
│   ├── recipe_crewai.json      # Same stack with CrewAI swapped in for LangGraph
│   └── recipe_llamastack.json  # CrewAI + Langfuse v3 + Traefik with vLLM swapped
│                               # for llamastack proxy → OCI GenAI DAC endpoint
│
└── deployment_group/           # Per-pack deployment_group recipes (see TODO.md)
    ├── cuopt/                  # ⚠ not yet extracted from terraform
    ├── vss/                    # ⚠ not yet extracted from terraform
    ├── paas-rag/               # ⚠ not yet extracted from terraform
    ├── dox-pack/               # ⚠ not yet extracted from terraform
    └── warehouse-pick-path/    # ⚠ not yet extracted from terraform
```

## Submitting a sample

```bash
TOKEN=$(./manage.py drf_create_token <username> | awk '{print $NF}')
curl -X POST http://127.0.0.1:8000/deployment/ \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  --data @sample_blueprints/service/llamastack.json
```

For deployment-group recipes, the shared CPU pool must already exist (deploy
`sample_blueprints/shared_node_pool/cpu-shared-pool.json` once first), since
the agent-factory blueprints reference it via the
`corrino/pool-shared-any=true` label.

## Substitution placeholders

A few values are tenancy-specific. Search for these strings before deploying:

| Placeholder | What to replace with |
| --- | --- |
| `REPLACE_WITH_YOUR_COMPARTMENT_OCID` | the OCID of the compartment that owns the OKE cluster |
| `141-147-13-233.nip.io` (in agentic_starter_pack) | your cluster's public-endpoint base (see `corrino-configmap.PUBLIC_ENDPOINT_BASE`) |
| `iduyx1qnmway` (in image registry URLs) | your OCIR tenancy namespace |
| `pr-d74b10d` (llamastack image tag) | a published tag from the `ogx-oci` repo |
| `eu-frankfurt-1` (OCI region) | your tenancy's GenAI-enabled region |

## See also

- [`docs/sample_blueprints.md`](../docs/sample_blueprints.md) — pack-by-pack walkthroughs
- [`.claude/rules/recipes.md`](../.claude/rules/recipes.md) — recipe + deployment_group gotchas
- [`tests/integration/`](../tests/integration/) — smoke tests that POST these blueprints

## TODO (follow-up PR)

The cuopt / vss / paas_rag / dox_pack / warehouse-pick-path blueprints below
have not been extracted yet from
`ai-accelerator-tf/blueprint_files.tf`. Each one references several layers of
terraform locals (`local.starter_pack_config.*`, `var.compartment_ocid`,
`local.backend_ingress_annotations_corrino`, ...) that need concrete
substitution. See [TODO.md](./TODO.md) for the full punch list.
