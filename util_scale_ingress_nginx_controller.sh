#!/usr/bin/env bash
echo scale number of replicas to $1
kubectl scale --replicas=$1 deployment ingress-nginx-controller -n ingress-nginx
