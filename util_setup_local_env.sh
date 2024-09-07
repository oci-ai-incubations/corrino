#!/usr/bin/env bash

if [ -z "$1" ]
  then
    echo "using default local.env"
    env_file="./local.env"
  else
    echo "using " $1
    env_file="$1"
fi

set -a; source $env_file; set +a
source venv/bin/activate
alias k=kubectl
echo OCI_CLI_PROFILE: $OCI_CLI_PROFILE
k config use-context $KUBECTL_CONTEXT
