#!/usr/bin/env bash

pushd .
rm -rf tmp-build
mkdir tmp-build
cp -r build/pod_utilities tmp-build
cp -r pod_utilities tmp-build
cd tmp-build/pod_utilities
tree


docker build --platform=linux/amd64 -t pod-util-amd64:latest .
docker tag pod-util-amd64:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-amd64-latest
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-amd64-latest

docker tag pod-util-arm64:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-arm64-latest
docker build --platform=linux/arm64 -t pod-util-arm64:latest .
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:pod-util-arm64-latest

popd
