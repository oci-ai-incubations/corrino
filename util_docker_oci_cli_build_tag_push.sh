#!/usr/bin/env bash
docker build -f Dockerfile.oci.cli.Dockerfile --platform=linux/arm64 -t corrino-oci-cli:1.0 .
docker tag corrino-oci-cli:1.0 $OCIR_NAME/$TENANCY_NAME/corrino-oci-cli:1.0
docker push $OCIR_NAME/$TENANCY_NAME/corrino-oci-cli:1.0
