#!/usr/bin/env bash
kubectl create secret docker-registry ocirsecret --docker-server=$OCIR_NAME --docker-username=$DOCKER_USERNAME --docker-password=$DOCKER_PASSWORD --docker-email=$DOCKER_EMAIL