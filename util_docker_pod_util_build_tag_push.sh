#!/usr/bin/env bash

docker build -f build/pod_utilities/Dockerfile --platform=linux/amd64 -t pod-util-amd64:latest .
docker build -f build/pod_utilities/Dockerfile --platform=linux/arm64 -t pod-util-arm64:latest .

docker tag pod-util-amd64:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-amd64
docker tag pod-util-arm64:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-arm64

docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-amd64
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-arm64
