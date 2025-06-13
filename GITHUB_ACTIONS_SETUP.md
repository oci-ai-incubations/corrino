# GitHub Actions Coverage Setup

This repository includes automated code coverage testing through GitHub Actions. Here's what's available and how to use it.

## GitHub Actions Integration

The GitHub Actions workflows use the test settings automatically:

```yaml
- name: Run tests with coverage
  env:
    DJANGO_TESTING: "true"  # Optional: additional CI detection
  run: |
    coverage run --source='.' manage.py test --settings=project.test_settings
```

**Important**: All workflows now explicitly use `--settings=project.test_settings` to ensure proper mocking of external dependencies. This prevents import errors from Kubernetes, OCI, and other external services.


## Quick Start

1. **Adjust coverage thresholds**: Edit the `--fail-under` values
2. **Configure branches**: Update branch names to match your repo
3. **Optional: Set up Codecov**: Add `CODECOV_TOKEN` to repository secrets

## Configuration Options

### Coverage Thresholds
Edit these lines in the workflows:
```yaml
coverage report --fail-under=40  # Change 40 to your desired percentage
```

### Python Versions
For the full workflow, adjust the matrix:
```yaml
strategy:
  matrix:
    python-version: [3.9, 3.11, 3.13]  # Use only versions you need
```

### Branch Triggers
Update to match your branch names:
```yaml
on:
  push:
    branches: [ main, develop, staging ]  # Your branch names here
```

## Codecov Integration (Optional)

To upload coverage to Codecov:

1. **Sign up** at [codecov.io](https://codecov.io)
2. **Add repository** to Codecov
3. **Get token** from Codecov dashboard
4. **Add secret** to GitHub repository:
   - Go to: Repository → Settings → Secrets and variables → Actions
   - Add secret: `CODECOV_TOKEN` with your token value

The workflow will automatically upload coverage data to Codecov.

## Viewing Coverage Reports

### In GitHub Actions:
1. Go to **Actions** tab in your repository
2. Click on a workflow run
3. Download **coverage-reports** artifact
4. Extract and open `htmlcov/index.html`

### On Pull Requests:
- Coverage status comments appear automatically
- Click links to view detailed reports

### In Codecov (if configured):
- Visit your project dashboard at codecov.io
- View trends, file-level coverage, and more

## Workflow Status Badges

Add coverage badges to your README:

### GitHub Actions Badge:
```markdown
![Coverage](https://github.com/oci-ai-incubations/corrino/actions/workflows/simple-coverage.yml/badge.svg)
```

### Codecov Badge (if using Codecov):
```markdown
[![codecov](https://codecov.io/gh/USERNAME/REPO/branch/main/graph/badge.svg)](https://codecov.io/gh/USERNAME/REPO)
```

## Troubleshooting

### Workflow Fails Due to Dependencies
- Check that all required dependencies are in `requirements.txt`
- Ensure test settings work in CI environment

### Coverage Threshold Too High
- Lower the `--fail-under` value temporarily
- Gradually increase as you add more tests

### Artifacts Not Uploading
- Check workflow permissions in repository settings
- Ensure `actions/upload-artifact@v4` has latest version

### Codecov Upload Fails
- Verify `CODECOV_TOKEN` is correctly set
- Check token permissions in Codecov dashboard

## Customization Examples

### Run Only on Main Branch
```yaml
on:
  push:
    branches: [ main ]
```

### Skip Coverage on Draft PRs
```yaml
jobs:
  test-coverage:
    if: github.event.pull_request.draft == false
```

### Different Thresholds by Branch
```yaml
- name: Enforce coverage
  run: |
    if [[ "${{ github.ref }}" == "refs/heads/main" ]]; then
      coverage report --fail-under=80
    else
      coverage report --fail-under=60
    fi
```

### Matrix Strategy for Databases
```yaml
strategy:
  matrix:
    python-version: [3.11]
    database: [sqlite, postgres]
```

## Best Practices

1. **Start with Simple Coverage** workflow, then add complexity as needed
2. **Set realistic thresholds** - start low and gradually increase
3. **Use branch protection rules** to require passing coverage checks
4. **Review coverage reports** regularly to identify gaps
5. **Don't chase 100% coverage** - focus on meaningful tests

## Performance Tips

1. **Cache dependencies** (already included in workflows)
2. **Run coverage only on one Python version** for speed
3. **Use artifacts** instead of external services for private repos
4. **Skip HTML generation** in CI for faster builds

## Integration with Branch Protection

To require coverage checks before merging:

1. Go to: Repository -> Settings -> Branches
2. Add rule for your main branch
3. Enable: "Require status checks to pass before merging"
4. Select your coverage workflow

Now PRs cannot be merged without passing coverage checks!

## Support

If you encounter issues:
1. Check workflow logs in GitHub Actions
2. Review the main `COVERAGE_README.md` for local testing
3. Test coverage locally first: `python manage.py test_coverage`
4. Ensure your test settings work: `python manage.py test --settings=project.test_settings`

Existing tests work unchanged because the test settings handle mocking at the import level.

## Benefits of This Approach 