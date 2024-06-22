#!/usr/bin/env bash
docker build -f Dockerfile.kitchen.Dockerfile --platform=linux/amd64 -t corrino-kitchen:1.0 .
#docker tag corrino-kitchen:1.0 $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:corrino-kitchen
#docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:corrino-kitchen
