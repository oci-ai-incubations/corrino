# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_autoscaling"
manifest_type = "deployment"
template_name = "recipe_autoscaling_template.yaml"


class PodAutoScalingCommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        logger.debug(f"{cmd.is_pod_autoscaling_enabled()=}")
        if not cmd.is_pod_autoscaling_enabled():
            return True

        ClusterInterface.update_prometheus_configmap(cmd)
        logger.debug("Running pod autoscaling...")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_namespace_scoped_crd_if_needed(
            cmd=cmd, context_key=context, crd_plural_name="scaledobjects"
        )


class PodAutoScalingDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if not cmd.is_pod_autoscaling_enabled():
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        ClusterInterface.update_prometheus_configmap(cmd, remove=True)
        # Need to delete the keda scaled object after this.
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
