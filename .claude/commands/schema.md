# Generate OpenAPI Schema

Generates the OpenAPI 3.0 schema from the live DRF code. Requires env vars loaded and postgres running.

```bash
source util_setup_local_env.sh && ./manage.py spectacular --color --file docs/api/openapi.yml
```

The output `docs/api/openapi.yml` contains the full API spec. Check for any warnings in the output — the CI workflow treats warnings as failures.
