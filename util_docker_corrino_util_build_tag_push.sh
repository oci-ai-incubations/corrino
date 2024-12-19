echo THIS HAS BEEN DEPRECATED
# Support for OCI CLI calls was consolidated to pod_utilities

##!/usr/bin/env bash
#
#pwd
#cd build
#cd corrino-util
#
#docker build -f Dockerfile --platform=linux/arm64 -t oci-util-arm64:1.0 .
#docker build -f Dockerfile --platform=linux/amd64 -t oci-util-amd64:1.0 .
#
#docker tag oci-util-arm64:1.0 $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-util-arm64
#docker tag oci-util-amd64:1.0 $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-util-amd64
#
#docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-util-arm64
#docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-util-amd64
#
#cd ..
#cd ..
