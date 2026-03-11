# Create a Feature Branch

Create and switch to a new branch for the current feature. Must be run from main or a clean state.

## Usage
```
/branch <name>
```
Where `<name>` is a short kebab-case description of the feature (e.g. `workspace-deployment-groups`, `add-service-port-exporter`).

## Steps

1. Confirm the working tree is clean (or stash if needed):
```bash
git status
```

2. Create and switch to the branch:
```bash
git checkout -b <name>
```

3. Confirm:
```bash
git branch
```
