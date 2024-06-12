from api.clients.oci_dao import OciContainerEngineDao, OciWorkRequestDao
from api.control_plane.handlers.handler_exceptions import RecipeError, CommissioningError, ProvisioningError, \
    DecommissioningError
from utils import Cmd
from django.conf import settings
import logging
import oci

from utils.utils_dictionary import get_dictionary_value

logger = logging.getLogger("app")


class NodePoolStep(object):
    """
    If no node pool ID exists, attempt to provision the pool.  If errors occur, report and terminate.
    Ephemeral error examples are no shape instance available, a dependency is not available yet etc.
    Recoverable error examples include permissions / not authorized.  Fatal error examples are logic issues.

    If node pool ID exists, evaluate pool to be certain it meets recipe requirements and is ready for service.
    Confirm readiness of pool and nodes.  If errors or issues are detected, take corrective action if needed
    and report issues if present.
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        try:
            cls.issue_create_node_pool_request_if_needed(cmd)
            return cls.evaluate_is_work_request_completed(cmd) and cls.evaluate_is_node_pool_ready(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def evaluate_is_node_pool_ready(cls, cmd: Cmd) -> bool:
        """
        """

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id:
            node_pool = OciContainerEngineDao.get_node_pool(node_pool_id=node_pool_id)
            node_pool_state = node_pool.lifecycle_state
            node_pool_state_details = node_pool.lifecycle_details

            if node_pool_state == 'ACTIVE':
                return True
            else:
                cmd.add_log(f'node pool lifecycle state / {node_pool_state} /details / {node_pool_state_details}')

        return False


    @classmethod
    def evaluate_is_work_request_completed(cls, cmd: Cmd) -> bool:
        """
        """

        work_request_id = cmd.get_data('node_pool_create_request_id')
        if work_request_id:

            work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
            status = work_request.status
    
            if status == 'SUCCEEDED':
                cmd.add_log(f'{cls.__name__} / node pool successfully created')
                return True
    
            elif status == "ERROR":
                raise CommissioningError(f'{cls.__name__} / unable to provision node pool')
    
            else:
                # the work request is still processing ... need to wait
                cmd.add_log(f'{cls.__name__} / node pool provisioning state / {status}')

        return False
    

    @classmethod
    def issue_create_node_pool_request_if_needed(cls, cmd: Cmd):
        """
        Marshals information for the OCI client call.
        """

        # if there is an existing work request, done

        node_pool_create_request_id = cmd.get_data('node_pool_create_request_id')
        if node_pool_create_request_id:
            return

        recipe = cmd.get_data('recipe', required=True)
        recipe_name = recipe.get('name')
        node_desc = recipe.get('node')

        if node_desc is None:
            raise RecipeError(f'node descriptor / not found')

        compartment_id = cmd.get_data('compartment_id', required=True)
        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        pool_name = cls.assign_pool_name(recipe_name)
        node_count = node_desc.get("node_count")
        node_shape = node_desc.get("node_shape")
        node_memory_in_gbs = node_desc.get("node_memory_in_gbs")
        ocpu_count = node_desc.get("ocpu_count")

        cmd.add_log(f'{cls.__name__} / create_node_pool')
        work_request = OciContainerEngineDao.create_node_pool(compartment_id=compartment_id,
                                                                  cluster_id=oke_cluster_id,
                                                                  pool_name=pool_name,
                                                                  pool_size=node_count,
                                                                  node_shape=node_shape,
                                                                  node_memory_in_gbs=node_memory_in_gbs,
                                                                  node_ocpu_count=ocpu_count)

        logger.debug(f'node_pool_create_request / {work_request}')
        cmd.add_data('node_pool_create_request_id', work_request.id)

        resources = work_request.resources
        for resource in resources:
            if resource.entity_type == 'nodepool':
                node_pool_id = resource.identifier
                cmd.add_data('node_pool_id', node_pool_id)
                cmd.add_log(f'{cls.__name__} / node pool id / {node_pool_id}')
                break


    @classmethod
    def assign_pool_name(cls, recipe_name):
        return recipe_name.lower().replace(' ', '-')



class NodePoolDecommissionStep(object):
    """
    If a record of a node pool ID exists in the command, attempt to discard the pool. If errors occur,
    report and mark as fatal error.
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        try:
            cls.issue_delete_node_pool_request_if_needed(cmd)
            return cls.evaluate_is_delete_node_pool_request_completed(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def evaluate_is_delete_node_pool_request_completed(cls, cmd: Cmd) -> bool:

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id is None:
            return False

        work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
        status = work_request.status

        if status == 'SUCCEEDED':
            cmd.add_log(f'{cls.__name__} / node pool successfully deleted')
            return True

        elif status == "ERROR":
            raise DecommissioningError(f'{cls.__name__} / unable to delete node pool')

        else:
            # the work request is still processing ... need to wait
            cmd.add_log(f'{cls.__name__} / node pool delete state / {status}')
            return False


    @classmethod
    def issue_delete_node_pool_request_if_needed(cls, cmd: Cmd):

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id:
            return

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id is None:
            raise DecommissioningError('node_pool_id not found')

        cmd.add_log(f'{cls.__name__} / delete_node_pool')
        work_request = OciContainerEngineDao.delete_node_pool(node_pool_id=node_pool_id)
        logger.debug(f'node_pool_delete_request / {work_request}')
        cmd.add_data('node_pool_delete_request_id', work_request.id)


