# Corrino documentation

Reference material for the Corrino control plane. The top-level
[`../README.md`](../README.md) is the entry point for new contributors;
this directory holds the longer-form material it links into.

## Getting started

- [getting-started.md](getting-started.md) — environment setup, runserver, drf
  auth token bootstrap.

## Architecture

- [architecture.md](architecture.md) — the original control-plane specification
  (request flow, recipe vocabulary, handler lifecycle, OCI / OKE primitives).

## API

- [openapi-schema.md](openapi-schema.md) — how the OpenAPI 3.0 spec is generated
  with drf-spectacular, and which DRF decorators / utilities feed into it.
- [api/openapi.yml](api/openapi.yml) — the generated OpenAPI 3.0 spec for the
  Corrino REST surface (rebuild with `./manage.py spectacular --file
  docs/api/openapi.yml`; `/schema/` and `/swagger-ui/` serve it live).

## Conventions for contributors

Conventions are kept close to where they bite — see [`.claude/rules/`](../.claude/rules/):

- [`api.md`](../.claude/rules/api.md) — DRF + handler lifecycle + exporters
- [`recipes.md`](../.claude/rules/recipes.md) — deployment_group + probe + service-port wiring
- [`testing.md`](../.claude/rules/testing.md) — test-class + mocking + logger conventions
- [`workflow.md`](../.claude/rules/workflow.md) — branch → test → commit → push → PR
- [`ci.md`](../.claude/rules/ci.md) — what runs in CI and how to reproduce locally

If you use OpenAI Codex instead of Claude, [`../AGENTS.md`](../AGENTS.md) is the
tool-specific equivalent of [`../CLAUDE.md`](../CLAUDE.md); both point at the
same rules.
