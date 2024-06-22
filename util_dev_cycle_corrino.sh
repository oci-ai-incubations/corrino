#!/usr/bin/env bash
kubectl delete -f k8s_corrino_control_plane.yaml
docker build -f Dockerfile --platform=linux/amd64 -t corrino:1.0 .
docker tag corrino:1.0 $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-corrino-control-plane
docker push $OCIR_NAME/$TENANCY_NAME/$OCIR_REPO_NAME:oci-corrino-control-plane
kubectl apply -f k8s_corrino_control_plane.yaml
kubectl get all