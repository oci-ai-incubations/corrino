#!/usr/bin/env bash
export IMAGE_NAME=oci-corrino-cp-`cat VERSION`
docker build -f build/corrino-backend/Dockerfile --platform=linux/amd64 -t oci-corrino-cp:latest .
docker tag oci-corrino-cp:latest $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:$IMAGE_NAME
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:$IMAGE_NAME
