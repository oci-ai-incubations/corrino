# Run Tests

Always source the environment before running tests. PostgreSQL must be running (`docker-compose up -d`).

## Usage
```
/test [target]
```
`target` is optional. If omitted, runs all tests.

## Commands

Run all tests:
```bash
source util_setup_local_env.sh && ./manage.py test
```

Run a specific module:
```bash
source util_setup_local_env.sh && ./manage.py test <module>
```

Run a specific class:
```bash
source util_setup_local_env.sh && ./manage.py test <module>.<ClassName>
```

Run a single method:
```bash
source util_setup_local_env.sh && ./manage.py test <module>.<ClassName>.<test_method>
```

## Module reference

| What to test | Module path |
|---|---|
| Handlers (kong, secrets, etc.) | `api.handlers.tests.test_<name>` |
| Control plane / Digest | `api.control_plane.tests` |
| Validators | `api.control_plane.validator.tests` |
| Exporters | `api.control_plane.exporter.tests` |
| JSON schema | `api.json_schema.tests.tests` |
| Manifests | `api.manifests.tests.tests` |
| Models / API | `api.tests` |
| SDK | `api.sdk.tests` |
| Utils | `utils.tests` |

## With integration tests enabled
```bash
source util_setup_local_env.sh && TEST_ENABLE_INTEGRATION_TESTS=true ./manage.py test
```

Now execute the test command for the user's requested target.
