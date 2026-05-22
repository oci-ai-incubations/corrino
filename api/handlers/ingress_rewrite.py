# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_ingress_rewrite"
manifest_type = "deployment"
template_name = "recipe_ingress_rewrite_template.yaml"


class RewriteIngressCommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if cmd.is_service_entrypoint_type_load_balancer() is True:
            return True

        if cmd.is_service_endpoint_enabled() is False:
            return True

        if cmd.is_using_inference_gateway():
            return True

        if cmd.is_rewrite_ingress_enabled() is False:
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class RewriteIngressDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if cmd.is_service_endpoint_enabled() is False:
            return True

        if cmd.is_using_inference_gateway():
            return True

        if cmd.is_rewrite_ingress_enabled() is False:
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
