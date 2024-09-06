#!/usr/bin/env bash
set -a; source local.env; set +a
source venv/bin/activate
alias k=kubectl
echo OCI_CLI_PROFILE: $OCI_CLI_PROFILE
k config use-context $KUBECTL_CONTEXT
