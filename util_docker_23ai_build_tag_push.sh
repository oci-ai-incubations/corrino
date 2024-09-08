#!/usr/bin/env bash
pushd .
cd build/23ai
docker build -f Dockerfile --platform=linux/amd64 -t db23ai-test:latest .
docker tag db23ai-test:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:db23ai-test
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:db23ai-test
popd
