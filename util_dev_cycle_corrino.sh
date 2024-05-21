#!/usr/bin/env bash
docker build -f Dockerfile -t corrino:1.0 .
docker tag corrino:1.0 $OCIR_NAME/$TENANCY_NAME/corrino:1.0
docker push $OCIR_NAME/$TENANCY_NAME/corrino:1.0
kubectl delete -f k8s_corrino.yaml
sleep 3
kubectl apply -f k8s_corrino.yaml
kubectl get all