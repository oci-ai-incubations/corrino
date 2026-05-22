# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster_interface.instance_pools import InstancePools
from api.control_plane.cluster_interface.instance_resources import InstanceResources
from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class InstancePoolCommissionHandler(AbstractHandler):
    prefix = "Instance pool"

    @classmethod
    def get_display_name(cls):
        return "Instance Pool"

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

        if cmd.is_rdma_enabled():
            return True

        if not cmd.is_using_instance_pool():
            return True

        InstancePools.create_instance_pool_if_needed(cmd=cmd)
        is_instance_pool_ready = InstancePools.is_instance_pool_ready(cmd)

        if is_instance_pool_ready:
            cmd.add_log(f"{cls.prefix} / ready")
            return True

        cmd.add_log("Instance Pool / not ready / waiting")
        return False


class InstancePoolMonitoringHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Instance Pool Monitoring"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Remain on this step indefinitely
        """

        if not cmd.is_shared_pool_mode():
            return True

        # should-skip predicate; keep guards explicit
        if cmd.is_rdma_enabled():
            return True

        if not cmd.is_using_instance_pool():  # noqa: SIM103
            return True

        return False


class InstancePoolDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Instance Pool Decommission"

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

        if not cmd.is_using_instance_pool():
            return True

        if cmd.is_rdma_enabled():
            return True

        try:
            if cmd.is_recipe_bypassing_node_pool_provisioning():
                response = True
            else:
                InstancePools.delete_instance_pool_if_needed(cmd=cmd)
                response = InstancePools.is_instance_pool_deleted(cmd=cmd)

        except OCINotFoundError:
            cmd.add_log("Instance Pool / no longer in service / proceeding")
            response = True

        if response is True:
            # This must be cleaned up after instance pool is no longer using it.
            InstanceResources.delete_instance_configuration_if_needed(cmd=cmd)
            cmd.archive_property("instance_pool_id")
            cmd.archive_property("instance_config_id")

        return response
