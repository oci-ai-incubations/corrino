#!/usr/bin/env bash
docker build -f Dockerfile.kitchen.Dockerfile --platform=linux/amd64 -t corrino-kitchen:1.0 .
#docker tag corrino-kitchen:1.0 $OCIR_NAME/$TENANCY_NAME/corrino-kitchen:1.0
#docker push $OCIR_NAME/$TENANCY_NAME/corrino-kitchen:1.0
