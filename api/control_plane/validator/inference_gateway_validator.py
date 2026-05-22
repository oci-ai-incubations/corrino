# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import base64
import logging

from django.conf import settings

from api.control_plane.digest import Digest
from api.sdk.k8s_dao import KubernetesDao

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class InferenceGatewayValidator(AbstractValidator):
    prefix = "Inference Gateway"

    @classmethod
    def validate(cls, cmd: Digest):
        if not cmd.is_using_inference_gateway():
            return

        cls.check_inference_gateway_settings(cmd=cmd)
        cls.check_inference_gateway_api_key_unique(cmd=cmd)

    @classmethod
    def check_inference_gateway_settings(cls, cmd: Digest):
        if not settings.INFERENCE_GATEWAY_BASE:
            cmd.log_validation_error(f"{cls.prefix} / Inference gateway is not enabled.")

    @classmethod
    def check_inference_gateway_api_key_unique(cls, cmd: Digest):
        """Kong enforces unique api keys across all consumers."""
        if not cmd.is_inference_gateway_api_key_enabled():
            return

        logger.debug("InferenceGatewayValidator / check_inference_gateway_api_key_unique / starting")
        gateway_params = cmd.get_inference_gateway()
        logger.debug(f"{cls.prefix} / check_inference_gateway_api_key_unique / gateway_params: {gateway_params}")
        api_key = gateway_params.get(cmd.inference_gateway_api_key)
        if not api_key:
            return

        logger.debug(f"{cls.prefix} / check_inference_gateway_api_key_unique / api_key: {api_key}")
        try:
            existing_secrets = KubernetesDao.list_secrets(namespace="default")
            for secret in existing_secrets:
                # Check if the secret contains the kong label
                if secret.metadata.labels and secret.metadata.labels.get("konghq.com/credential") == "key-auth":
                    secret_data = secret.data or {}
                    existing_key_b64 = secret_data.get("key")
                    if existing_key_b64:
                        try:
                            existing_key = base64.b64decode(existing_key_b64).decode("utf-8")
                            if existing_key == api_key:
                                cmd.log_validation_error(
                                    f"{cls.prefix} / Inference gateway API key {api_key} is not unique. "
                                    f"Existing secret: {secret.metadata.name}."
                                )
                                return
                        except Exception as e:
                            cmd.log_validation_error(
                                f"{cls.prefix} / Error decoding existing API key: {e} / {existing_key_b64}"
                            )
                            return
        except Exception as e:
            cmd.log_validation_error(f"{cls.prefix} / Error listing existing secrets: {e}")
            return
