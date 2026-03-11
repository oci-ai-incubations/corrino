# Feature Development Workflow

For every feature, follow these steps in order:

## 1. Create a branch
```bash
git checkout -b <descriptive-branch-name>
```
Branch name should be short and kebab-case describing the feature (e.g. `workspace-deployment-groups`, `add-service-port-exporter`).

## 2. Implement the feature and write tests
- Write the feature code
- Write tests in the co-located test file for every module changed (see `.claude/rules/testing.md`)
- Do not proceed to step 3 until tests are written

## 3. Run tests locally — they must pass
```bash
source util_setup_local_env.sh && ./manage.py test <relevant.test.module>
```
Fix any failures before proceeding. Do not commit failing tests.

## 4. Commit and push
```bash
git add <specific files>
git commit -m "<message>"
git push -u origin <branch-name>
```

## 5. Open a PR if one does not already exist
```bash
gh pr list --head <branch-name>   # check first
gh pr create --title "<title>" --body "..."
```
PR body should include a summary of what changed and why, and a test plan.
