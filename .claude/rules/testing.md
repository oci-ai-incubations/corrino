# Testing Rules

## Every change requires tests
Every code change must be accompanied by relevant unit tests in the co-located test file for the module being changed. Do not skip this.

## Environment setup before running tests
Always run `source util_setup_local_env.sh` before any `./manage.py test` invocation. This loads `local.env` and switches the kubectl context. Without it, the K8s client will fail to initialize.

## Test runner
Use `./manage.py test` — not pytest. PostgreSQL must be running (`docker-compose up -d`) for any test that uses `django.test.TestCase`.

## Test file locations
Tests are co-located with the module they test:
- `api/handlers/tests/test_<name>.py` for handlers
- `api/control_plane/tests.py`, `validator/tests.py`, `exporter/tests.py` for control plane
- `api/tests.py` for models
- `api/sdk/tests.py`, `utils/tests.py` for SDK/utils

## Test class conventions
- Use `django.test.TestCase` when the test touches the database or Django ORM
- Use `unittest.TestCase` when no database is needed (pure unit tests)
- Mock `Digest` with `Mock(spec=Digest)` — never construct a real one unless the test specifically needs real Digest behavior
- Patch cluster/OCI calls at the point of use: `@patch('api.handlers.my_handler.ClusterInterface.some_method')`
- First line of every test method: `logger.info(f'{self.__class__.__name__} / {self._testMethodName}')`
- Logger: `logger = logging.getLogger("test")`

## Integration tests
Gate with `@skip` or `settings.TEST_ENABLE_INTEGRATION_TESTS`. Run with:
```bash
TEST_ENABLE_INTEGRATION_TESTS=true ./manage.py test
```
