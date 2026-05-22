#!/usr/bin/env bash
# Activates the local venv, loads env vars from a *.local.env file, and
# switches kubectl to the cluster that env file targets.
#
# Usage:  source util_setup_local_env.sh [region.local.env]
#         source util_setup_local_env.sh                  # defaults to local.env

if [ -z "$1" ]; then
  env_file="./local.env"
  echo "using default local.env"
else
  env_file="$1"
  echo "using $env_file"
fi

if [ ! -f "$env_file" ]; then
  echo "ERROR: env file '$env_file' not found." >&2
  echo "  Available env files:" >&2
  ls -1 ./*.local.env ./*.env 2>/dev/null | sed 's/^/    /' >&2 || true
  echo "  Copy local.template.env to local.env (or a region-specific file) and try again." >&2
  return 1 2>/dev/null || exit 1
fi

set -a; source "$env_file"; set +a

if [ -f venv/bin/activate ]; then
  source venv/bin/activate
else
  echo "WARN: venv/bin/activate not found — run 'python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt' first." >&2
fi

echo "OCI_CLI_PROFILE: ${OCI_CLI_PROFILE:-(unset)}"

if [ -n "${KUBECTL_CONTEXT:-}" ]; then
  kubectl config use-context "$KUBECTL_CONTEXT"
else
  echo "WARN: KUBECTL_CONTEXT not set in $env_file — kubectl context not switched." >&2
fi
