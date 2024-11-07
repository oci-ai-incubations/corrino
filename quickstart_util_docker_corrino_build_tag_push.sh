#!/usr/bin/env bash
docker build -f build/corrino-backend/Dockerfile --platform=linux/amd64 -t corrino-qs:1.0 .
docker tag corrino-qs:1.0 $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-corrino-control-plane-qs
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-corrino-control-plane-qs
