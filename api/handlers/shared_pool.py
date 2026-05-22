# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane import NO_OKE_SUPPORT_SHAPES
from api.control_plane.cluster import ClusterInterface
from api.control_plane.cluster_interface.availability_domains import AvailabilityDomainCoordinator
from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError, ProvisioningNoHostCapacityError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class SharedNodePoolHandler(AbstractHandler):
    @classmethod
    def get_display_name(cls):
        return "Shared Node Pool"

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

        if cmd.is_using_instance_pool():
            return True

        if cmd.get_recipe_shape() in NO_OKE_SUPPORT_SHAPES:
            return True

        while True:
            try:
                ClusterInterface.create_shared_node_pool_if_needed(cmd)
                is_node_pool_ready = ClusterInterface.is_node_pool_ready(cmd)

                if is_node_pool_ready:
                    cmd.add_log("Shared Node Pool / ready")
                    AvailabilityDomainCoordinator.mark_nominated_availability_domain_as_successful(cmd)
                    return True

                cmd.add_log("Node Pool / not ready / waiting")
                return False

            except ProvisioningNoHostCapacityError as no_capacity:
                cls.handle_no_host_capacity(cmd, no_capacity)

    @classmethod
    def handle_no_host_capacity(cls, cmd: Digest, no_capacity):
        """
        Confirm there are still additional availability domains to check.
        If so, clear node_pool_worker_request id and try again.
        """

        if AvailabilityDomainCoordinator.has_untried_availability_domains_nominations(cmd=cmd) is True:
            current_nominee = AvailabilityDomainCoordinator.get_nominated_availability_domain(cmd=cmd)
            cmd.add_log(f"Shared Node Pool / {current_nominee} / no host capacity")
            ClusterInterface.archive_node_pool_create_request_id(cmd=cmd)
            return True

        raise no_capacity


class SharedNodePoolMonitoringHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "Shared Node Pool Monitoring"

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

        if cmd.is_rdma_enabled():  # noqa: SIM103
            return True
        # FIXME add some cool stuff here to check on the node pool
        # cmd.add_log(f'Shared Node Pool / nominal *')
        return False


class SharedNodePoolDecommissionHandler(AbstractHandler):
    """
    If a record of a node pool ID exists in the command, attempt to discard the pool.
    Some variant cases are handled such as we have a node pool ID, but the pool no longer exists.
    """

    @classmethod
    def get_display_name(cls):
        return "Shared Node Pool Decommission"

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
        if cmd.is_rdma_enabled():
            return True
        if cmd.get_recipe_shape() in NO_OKE_SUPPORT_SHAPES:
            return True
        try:
            if cmd.is_recipe_bypassing_node_pool_provisioning():
                response = True
            else:
                ClusterInterface.delete_node_pool_if_needed(cmd)
                response = ClusterInterface.is_node_pool_deleted(cmd)

        except OCINotFoundError:
            cmd.add_log("Shared Node Pool / no longer in service / proceeding")
            response = True

        if response is True:
            cmd.archive_property("shared_node_pool_id")
            cmd.archive_property("shared_node_pool_create_request_id")
            cmd.archive_property("shared_node_pool_delete_request_id")

        return response
