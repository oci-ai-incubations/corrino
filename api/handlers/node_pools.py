import logging

from api.control_plane.digest import Digest
from api.control_plane.cluster import ClusterInterface
from api.exceptions import ProvisioningNoHostCapacityError
from api.handlers.abstract_handler import AbstractHandler

logger = logging.getLogger("corrino")

class NodePoolHandler(AbstractHandler):

    @classmethod
    def get_display_name(cls):
        return 'Node Pool'

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
       CP entry point.
        """

        if cmd.is_recipe_bypassing_node_pool_provisioning():
            return True

        while True:
            try:
                ClusterInterface.create_node_pool_if_needed(cmd)
                request_completed = ClusterInterface.is_node_pool_work_request_completed(cmd)
                node_pool_ready = ClusterInterface.is_node_pool_ready(cmd)

                if request_completed and node_pool_ready:
                    ClusterInterface.mark_nominated_availability_domain_as_successful(cmd)
                    return True

                return False

            except ProvisioningNoHostCapacityError as no_capacity:
                cls.handle_no_host_capacity(cmd, no_capacity)



    @classmethod
    def handle_no_host_capacity(cls, cmd: Digest, no_capacity):
        """
        Confirm there are still additional availability domains to check.
        If so, clear node_pool_worker_request id and try again.
        """

        if ClusterInterface.has_untried_availability_domains_nominations(cmd=cmd) is True:
            current_nominee = ClusterInterface.get_nominated_availability_domain(cmd=cmd)
            cmd.add_log(f'Node Pool / {current_nominee} / no host capacity')
            ClusterInterface.clear_node_pool_create_request_id(cmd=cmd)
            return True

        raise no_capacity



class NodePoolDecommissionHandler(AbstractHandler):
    """
    If a record of a node pool ID exists in the command, attempt to discard the pool. If errors occur,
    report and mark as fatal error.
    """

    @classmethod
    def get_display_name(cls):
        return 'node pool decommission'

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
       CP entry point.
        """

        if cmd.is_recipe_bypassing_node_pool_provisioning():
            return True

        try:
            ClusterInterface.delete_node_pool_if_needed(cmd)
            return ClusterInterface.is_delete_node_pool_request_completed(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


