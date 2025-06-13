# Test Suite Organization

This directory contains all tests for the Corrino Django project, organized by functionality and separated from the main codebase.

## Directory Structure

```
tests/
├── settings/                    # Test configuration and settings
│   ├── test_settings.py        # Main Django test settings
│   ├── django_settings.py      # Django test discovery configuration
│   ├── compute.py              # ComputeInterface mocks
│   ├── database.py             # Database configuration with PostgreSQL/SQLite fallback
│   ├── kubernetes.py           # Kubernetes API mocks
│   ├── oci.py                  # Oracle Cloud Infrastructure mocks
│   ├── oracle.py               # Oracle Database mocks
│   ├── patching.py             # Module patching utilities
│   ├── validators.py           # Validator mock classes
│   └── mocks.py                # Mock class aggregation
├── utils/                      # Test utilities and base classes
│   └── base.py                 # Base test classes with common setup
├── api/                        # API and model tests
│   └── test_models.py          # Django model tests
└── control_plane/              # Control plane and validator tests
    ├── test_validators.py      # Validator logic tests
    └── test_integration.py     # Integration tests
```

## Running Tests

### All Tests
```bash
python manage.py test --settings=tests.django_settings
```

### Specific Test Categories
```bash
# API/Model tests only
python manage.py test tests.api --settings=tests.django_settings

# Control plane tests only
python manage.py test tests.control_plane --settings=tests.django_settings

# Specific test class
python manage.py test tests.api.test_models.DeploymentModelTest --settings=tests.django_settings
```

### With Coverage
```bash
./run_tests_with_coverage.sh
```

## Test Configuration

### Django Settings
- **Main test settings**: `tests/settings/test_settings.py`
- **Django discovery**: `tests/django_settings.py` (used by test runner)

### Database Configuration
- **PostgreSQL**: Automatically detected and used if available
- **SQLite fallback**: Used when PostgreSQL is not available
- **JSON field operations**: Enabled only with PostgreSQL

### Mock Infrastructure
All external dependencies are mocked:
- **Kubernetes API**: Complete client and model mocking
- **OCI Services**: Identity, Compute, Object Storage, etc.
- **Oracle Database**: Connection mocking
- **External Services**: No network calls during testing

## Base Test Classes

### `BaseAPITestCase`
Use for tests that need comprehensive external service mocking:
```python
from tests.utils.base import BaseAPITestCase

class MyTest(BaseAPITestCase):
    def test_something(self):
        # External services are automatically mocked
        pass
```

### `BaseValidatorTestCase` 
Specialized for validator testing with additional validation setup.

### `IntegrationTestCase`
For tests that require real external connections (disabled by default).

## Adding New Tests

### 1. Choose the Right Location
- **API/Model tests** → `tests/api/`
- **Validator/Business logic** → `tests/control_plane/`
- **Utility functions** → `tests/utils/`

### 2. Use Appropriate Base Classes
```python
from tests.utils.base import BaseAPITestCase

class NewFeatureTest(BaseAPITestCase):
    def test_new_functionality(self):
        # Your test code here
        pass
```

### 3. Follow Naming Conventions
- Test files: `test_*.py`
- Test classes: `*Test` or `*Tests`
- Test methods: `test_*`

## Mock Infrastructure

### Adding New Mocks
1. **Create mock module**: Add to `tests/settings/`
2. **Update imports**: Add to relevant `__init__.py` or `mocks.py`
3. **Apply patches**: Update `patching.py` if needed

### Available Mock Classes
- `MockOciObjectStorageDao`: Object storage operations
- `MockComputeInterface`: Compute shapes and availability
- `MockDigest`: Recipe validation mocking
- `MockDedicatedNodePoolValidator`: Node pool validation

## Environment Variables

Set these for testing:
- `DJANGO_TESTING=true`: Enables test mode
- `POSTGRES_*`: PostgreSQL connection settings (optional)

## Coverage Reports

Coverage reports are generated in:
- **Terminal**: Displayed after test run
- **HTML**: `htmlcov/index.html`
- **XML**: `coverage.xml`

Current coverage: **50.71%**

## Troubleshooting

### Common Issues

1. **Import errors**: Ensure you're using `tests.django_settings`
2. **Database errors**: Check PostgreSQL connection or use SQLite fallback
3. **Mock failures**: Verify external services are properly mocked

### Debug Steps
1. Check test discovery: `python manage.py test --debug-mode`
2. Verify settings: `python manage.py check --settings=tests.django_settings`
3. Run single test: `python manage.py test tests.api.test_models.DeploymentModelTest.test_deployment_filter_queries --settings=tests.django_settings`

## CI/CD Integration

The GitHub Actions workflow automatically:
- Runs all tests on PR creation
- Generates coverage reports
- Posts coverage comments on PRs
- Enforces minimum coverage thresholds

See `.github/workflows/simple-coverage.yml` for workflow details. 