#!/usr/bin/env bash
echo $DOCKER_PASSWORD | docker login $OCIR_NAME --username $DOCKER_USERNAME --password-stdin