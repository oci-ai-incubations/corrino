# Testing Strategy

This document outlines the testing strategy for the Django project, focusing on clean separation between production code and test code.

## Core Principles

1. **No testing logic in production code** - Keep production code clean
2. **Comprehensive mocking** - Mock external dependencies properly
3. **Isolated tests** - Tests should not depend on external services
4. **Fast test execution** - Use in-memory databases and mocks

## Mocking Strategy

### External Services Mocked

- **Kubernetes API** - All kubernetes client interactions
- **OCI SDK** - Oracle Cloud Infrastructure SDK calls
- **Oracle Database** - Database connections (use SQLite for tests)
- **External HTTP APIs** - Any external service calls

### Implementation

#### 1. Test Settings (`tests/settings/test_settings.py`)

The test settings file uses `sys.modules` mocking to replace external dependencies before they're imported:

```python
# Mock entire modules before importing Django settings
setup_kubernetes_mocks()
setup_oci_mocks()
setup_oracledb_mocks()

from .settings import *
```

This approach:
- Keeps production code unchanged
- Mocks at the import level
- Works for all test scenarios
- No performance impact on production

#### 2. Base Test Classes (`tests/settings`)

Provides reusable test base classes:

```python
class MockedExternalServicesTestCase(TestCase):
    """Base test case that mocks external services"""
    # Automatically sets up mocks for all external services

class BaseApiTestCase(MockedExternalServicesTestCase):
    """Base test case for API tests"""
    # Inherits mocking + adds API-specific setup

class IntegrationTestCase(TestCase):
    """For tests that DO need real external connections"""
    # Only use when testing actual integrations
```

#### 3. Test-Specific Mocks (`tests/settings/mocks.py`)

Directory containing specific mock implementations:
- `k8s_mock.py` - Kubernetes client mocks
- Other service mocks as needed

## Usage Patterns

### For New Tests

See `./tests/settings/patching.py` and `./tests/settings/oci.py` for examples.

### For Existing Tests

Existing tests work unchanged because the test settings handle mocking at the import level.

## GitHub Actions Integration

The GitHub Actions workflows use the test settings automatically:

```yaml
- name: Run tests with coverage
  env:
    DJANGO_TESTING: "true"  # Optional: additional CI detection
  run: |
    python manage.py --settings=tests.django_settings
```

No special CI configuration needed - the test settings handle everything.

## Benefits of This Approach

### **Clean Production Code**
- No testing conditionals in production files
- No import-time testing logic
- Production code remains focused on business logic

### **Reliable Tests**
- Tests don't fail due to missing external services
- Consistent test environment across all machines
- Fast test execution (no network calls)

### **Easy Maintenance**
- Mocks are centralized and reusable
- Clear separation between test and production concerns
- Easy to update mocking strategy

### **CI/CD Friendly**
- No external service setup required in CI
- No environment-specific configuration
- Works the same locally and in CI



### Integration Tests (When Needed)
```python
from api.tests.base import IntegrationTestCase

class MyIntegrationTest(IntegrationTestCase):
    # Connects to real services (only if TEST_ENABLE_INTEGRATION_TESTS=True)
```

## Mock Configuration

### Kubernetes Mocks
- All client classes (CoreV1Api, AppsV1Api, etc.)
- Configuration loading (load_kube_config, load_incluster_config)
- Utils and custom objects

### OCI Mocks
- Identity clients
- Compute clients
- Networking clients

### Database Mocks
- Uses SQLite in-memory database
- No Oracle connection required
- Fast test execution

## Troubleshooting

### Import Errors
If you get import errors, ensure:
1. The test settings are being used: `--settings=tests.django_settings`
2. Mocks are set up before imports in test_settings.py
3. All required modules are mocked in `setup_*_mocks()` functions

### Mock Not Working
If a mock isn't working:
1. Check if the import path is correct
2. Verify the mock is set up before the import
3. Use `sys.modules` for import-time mocking
4. Consider using `patch` decorators for specific test methods

### Performance Issues
If tests are slow:
1. Ensure external services are properly mocked
2. Use in-memory SQLite database
3. Avoid actual network calls in mocks

## Best Practices

1. **Always use test settings**: `python manage.py test --settings=tests.django_settings`
2. **Inherit from base test classes** when possible
3. **Keep mocks simple** - don't over-engineer mock behavior
4. **Test both success and failure scenarios**
5. **Use integration tests sparingly** - only when necessary
6. **Keep production code clean** - no testing logic in business code 