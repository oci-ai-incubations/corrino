# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster_interface.cluster_networks import ClusterNetwork
from api.control_plane.cluster_interface.instance_resources import InstanceResources
from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class ClusterNetworkCommissionHandler(AbstractHandler):
    prefix = "Cluster Network"

    @classmethod
    def get_display_name(cls):
        return "Shared Node Pool Cluster Network"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        CP entry point.
        """

        if cmd.is_recipe_bypassing_node_pool_provisioning():
            return True

        if not cmd.is_shared_pool_mode():
            return True

        if not cmd.is_rdma_enabled():
            return True

        ClusterNetwork.create_cluster_network_if_needed(cmd=cmd)
        is_cluster_network_ready = ClusterNetwork.is_cluster_network_ready(cmd)

        if is_cluster_network_ready:
            cmd.add_log(f"{cls.prefix} / ready")
            return True

        cmd.add_log("Cluster Network / not ready / waiting")
        return False


class ClusterNetworkMonitoringHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Cluster Network Monitoring"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Remain on this step indefinitely
        """

        # should-skip predicate; keep guards explicit
        if not cmd.is_shared_pool_mode():
            return True
        if not cmd.is_rdma_enabled():  # noqa: SIM103
            return True

        return False


class ClusterNetworkDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Cluster Network Decommission"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        CP entry point.
        """

        if not cmd.is_shared_pool_mode():
            return True

        if not cmd.is_rdma_enabled():
            return True

        try:
            if cmd.is_recipe_bypassing_node_pool_provisioning():
                response = True
            else:
                ClusterNetwork.delete_cluster_network_if_needed(cmd=cmd)
                response = ClusterNetwork.is_cluster_network_deleted(cmd=cmd)

        except OCINotFoundError:
            cmd.add_log("Cluster Network / no longer in service / proceeding")
            response = True

        if response is True:
            # This must be cleaned up after cluster network is no longer using it.
            InstanceResources.delete_instance_configuration_if_needed(cmd=cmd)
            cmd.archive_property("cluster_network_id")
            cmd.archive_property("instance_config_id")

        return response
