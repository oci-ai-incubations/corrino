# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "kong_consumer"
manifest_type = "deployment"
template_name = "kong_consumer_template.yaml"


class KongConsumerCommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if not cmd.is_using_inference_gateway():
            return True
        # A single consumer consumes a secret, so a consumer is created when an API key is defined.
        # This is why we check for secrets.
        if not cmd.is_inference_gateway_api_key_enabled():
            cmd.add_log("Kong consumer / disabled / no secrets defined")
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_namespace_scoped_crd_if_needed(
            cmd=cmd, context_key=context, crd_plural_name="kongconsumers"
        )


class KongConsumerDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if not cmd.is_using_inference_gateway():
            return True

        if not cmd.is_inference_gateway_api_key_enabled():
            cmd.add_log("Kong consumer / disabled / no secrets defined")
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
