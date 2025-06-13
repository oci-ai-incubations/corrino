# Code Coverage Setup for Django Project

This Django project is configured with comprehensive code coverage analysis to help maintain code quality and ensure thorough testing.

## Prerequisites

Make sure you have the required packages installed:

```bash
pip install -r requirements.txt
```

The coverage setup includes:
- `coverage==7.3.2` - Core coverage analysis tool
- `django-coverage-plugin==3.1.0` - Django-specific coverage enhancements

## Running Tests with Coverage

You have multiple options to run tests with coverage:

### Option 1: Django Management Command (Recommended)

The most Django-idiomatic way:

```bash
# Run all tests with coverage
python manage.py test_coverage --settings=project.test_settings

# Run specific test classes or modules
python manage.py test_coverage api.tests.DeploymentModelTest --settings=project.test_settings
python manage.py test_coverage api.control_plane.tests --settings=project.test_settings

# Advanced options
python manage.py test_coverage --fail-under=80  --settings=project.test_settings # Fail if coverage < 80%
python manage.py test_coverage --no-html --settings=project.test_settings       # Skip HTML report
python manage.py test_coverage --html-only --settings=project.test_settings      # Generate only HTML report
python manage.py test_coverage --branch --settings=project.test_settings         # Include branch coverage
```

### Option 2: Shell Script

Quick and easy:

```bash
./run_tests_with_coverage.sh
```

### Option 3: Python Script

Alternative approach:

```bash
python coverage_runner.py
```

### Option 4: Manual Coverage Commands

For fine-grained control:

```bash
# Clear previous data
coverage erase

# Run tests with coverage
coverage run --source='.' manage.py test

# Generate reports
coverage report              # Terminal report
coverage html               # HTML report
coverage xml                # XML report for CI/CD
```

## Understanding Coverage Reports

### Terminal Report
Shows a summary of coverage for each file:
```
Name                          Stmts   Miss  Cover
-------------------------------------------------
api/__init__.py                   0      0   100%
api/models.py                   120     15    88%
api/views.py                     80     10    88%
-------------------------------------------------
TOTAL                           200     25    88%
```

### HTML Report
- Open `htmlcov/index.html` in your browser
- Interactive line-by-line coverage visualization
- Shows exactly which lines are covered/missed
- Sortable by various metrics

### XML Report
- Generated as `coverage.xml`
- Perfect for CI/CD integration
- Machine-readable format for automated analysis

## Coverage Configuration

The coverage behavior is configured in `.coveragerc`:

### Included in Coverage Analysis
- `api/` directory (main project code)
- `utils/` directory (utility functions)

### Excluded from Coverage Analysis
- To exclude files from coverage, add them to the `omit` section in the `.coveragerc` file in this directory.

### Coverage Thresholds
You can enforce minimum coverage requirements:

```bash
# Fail if total coverage is below 80%
python manage.py test_coverage --fail-under=80

# Or set it in your CI/CD pipeline
coverage report --fail-under=80
```

## CI/CD Integration

This project includes ready-to-use GitHub Actions workflows. See `GITHUB_ACTIONS_SETUP.md` for detailed setup instructions.

### Quick GitHub Actions Setup
1. Workflows are already created in `.github/workflows/`
2. Choose: `simple-coverage.yml` (recommended) or `test-coverage.yml` (full-featured)
3. Push to your main branch to trigger the first run
4. Optional: Add `CODECOV_TOKEN` secret for Codecov integration


## Project Test Structure

Tests are included under `tests` directory and grouped by function.

## Coverage Best Practices

### 1. Aim for High Coverage
- **Target**: 80-90% overall coverage
- **Critical code**: Aim for 95%+ coverage
- **New code**: Should always include tests

### 2. Focus on Meaningful Tests
- Don't just chase coverage percentages
- Write tests that actually validate business logic
- Test edge cases and error conditions

### 3. Regular Coverage Monitoring
```bash
# Check coverage before committing
python manage.py test_coverage --fail-under=80

# Review HTML report for uncovered areas
open htmlcov/index.html
```

### 4. Exclude Appropriate Code
Some code doesn't need coverage testing:
- Simple getters/setters
- Django boilerplate
- Debug-only code paths

Use `# pragma: no cover` for specific lines:
```python
def debug_function():  # pragma: no cover
    print("Debug info")
```

## Troubleshooting

### Coverage Module Not Found
```bash
pip install coverage django-coverage-plugin
```

### Low Coverage on Django Models
Make sure `django-coverage-plugin` is installed - it provides better Django model coverage.

### Missing Branch Coverage
Use the `--branch` flag:
```bash
python manage.py test_coverage --branch
```

### Performance Issues
Coverage analysis adds overhead. For faster development:
```bash
# Skip coverage for quick testing
python manage.py test

# Generate only terminal report
python manage.py test_coverage --no-html
```

## Coverage Goals

Set and monitor coverage targets:

| Component | Target Coverage |
|-----------|----------------|
| Models | 90%+ |
| Views/APIs | 85%+ |
| Business Logic | 95%+ |
| Utilities | 80%+ |
| Overall Project | 85%+ |

## Contributing

When contributing to this project:

1. **Write tests** for new functionality
2. **Maintain coverage** above the project threshold
3. **Run coverage analysis** before submitting PRs:
   ```bash
   python manage.py test_coverage --fail-under=80
   ```
4. **Review the HTML report** to ensure your code is properly tested

## Additional Resources

- [Coverage.py Documentation](https://coverage.readthedocs.io/)
- [Django Testing Documentation](https://docs.djangoproject.com/en/stable/topics/testing/)
- [Django Coverage Plugin](https://github.com/nedbat/django_coverage_plugin)

Happy testing!