# Commit, Push, and Open a Pull Request

Stages changed files, commits, pushes the branch, and opens a PR if one does not already exist.

## Usage
```
/pr
```

## Steps

### 1. Stage the relevant files
Only stage files changed for this feature — do not use `git add -A`:
```bash
git add <file1> <file2> ...
git diff --staged --stat
```

### 2. Commit with co-author trailer
```bash
git commit -m "$(cat <<'EOF'
<Short summary line>

<One or two sentences explaining what changed and why.>

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

### 3. Push the branch
```bash
git push -u origin <branch-name>
```

### 4. Check if a PR already exists
```bash
gh pr list --head <branch-name>
```

### 5. If no PR exists, create one
```bash
gh pr create --title "<title under 70 chars>" --body "$(cat <<'EOF'
## Summary
- <bullet describing what changed>
- <bullet describing why / what it enables>

## Test plan
- [ ] <test class and method count, e.g. "7 unit tests in GetWorkspaceDeploymentGroupsTests">
- [ ] All tests pass locally: `source util_setup_local_env.sh && ./manage.py test <module>`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```
