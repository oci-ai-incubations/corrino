# API and Architecture Rules

## OpenAPI / drf-spectacular
Every DRF ViewSet must implement `get_serializer_class()` so drf-spectacular resolves the correct serializer per action. Follow `api/drf/secrets.py` as the reference implementation.

## Handler lifecycle
New handlers in `api/handlers/` must implement the commission → poll → skip/fail lifecycle:
- Commission: perform the action (create the K8s or OCI resource)
- Poll: check until ready; return True on success, False to keep polling
- Skip: return True immediately if the step is not applicable to this recipe
- Fail: raise on hard errors

Handler names must match the `manager.py` registry key pattern: `deploy_*` (commission), `monitor_*` (polling), `decommission_*`. After creating a handler, register it in the `handlers` dict in `api/control_plane/manager.py` and add it to the appropriate `*_commission_steps` / `*_decommission_steps` list.

## New exporter types
To add a variable that can be passed between deployment group sub-deployments:
1. Subclass `AbstractExporter` in `api/control_plane/exporter/`
2. Implement `extract(cls, completed_command) -> str` and `get_export_type(cls) -> str`
3. Register via `ExportCollector.register_exporter(MyExporter)` in `api/control_plane/exporter/__init__.py`
