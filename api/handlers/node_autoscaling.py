# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster_interface.cluster_autoscaler import ClusterAutoscalerAddon
from api.control_plane.digest import Digest
from api.exceptions import RequiresEnhancedClusterError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class NodePoolAutoScalingCommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Cluster Autoscaler Addon"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if not cmd.is_node_autoscaling_enabled():
            return True

        if not ClusterAutoscalerAddon.is_enhanced_cluster(cmd):
            # I chose to make this breaking, as someone may miss the log and not realize
            # that autoscaling is not enabled.
            raise RequiresEnhancedClusterError(
                "Autoscaling Error / requires enhanced cluster but cluster type is basic"
            )

        if not cmd.is_shared_pool_mode() and cmd.is_recipe_using_shared_node_pool():
            return True

        while True:
            ClusterAutoscalerAddon.install_cluster_autoscaler_addon(cmd)
            is_addon_ready = ClusterAutoscalerAddon.is_autoscaler_addon_complete(cmd)

            if is_addon_ready:
                cmd.add_log("Autoscaler Add on / ready")
                # This is checked during decommission because the same method is used.
                cmd.archive_property("cluster_autoscaler_install_request_id")
                return True

            cmd.add_log("Autoscaler Add on / not ready / waiting")
            return False


class NodePoolAutoScalingDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Cluster Autoscaler Addon"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        logger.debug(f"{cmd.is_node_autoscaling_enabled()=}")
        if not cmd.is_node_autoscaling_enabled():
            return True

        if not cmd.is_shared_pool_mode() and cmd.is_recipe_using_shared_node_pool():
            return True

        while True:
            ClusterAutoscalerAddon.install_cluster_autoscaler_addon(cmd)
            is_addon_ready = ClusterAutoscalerAddon.is_autoscaler_addon_complete(cmd)

            if is_addon_ready:
                cmd.add_log("Autoscaler Decommission / ready")
                cmd.archive_property("cluster_autoscaler_install_request_id")
                return True

            cmd.add_log("Autoscaler Decommission / not ready / waiting")
            return False
