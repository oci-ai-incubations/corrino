import logging
from typing import List

from oci.core.models import InstanceConfigurationLaunchInstanceAgentConfigDetails


from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError, DecommissioningError, OCINotFoundError
from api.sdk.oci_dao import OciComputeManagementDao
from .instance_agent_config import InstanceAgentConfigBuilder
from .instance_resources import InstanceResources
from project import settings

logger = logging.getLogger("control")

class InstancePools(object):
    """ Manages components and creation of instance pools given the recipe digest. """

    prefix = "Instance Pools"

    @classmethod
    def configure_instance_agent(cls) -> List[InstanceConfigurationLaunchInstanceAgentConfigDetails]:
        """ Builds instance agent plugins for instance pools. """
        return (
            InstanceAgentConfigBuilder()
            .add_plugin("Management Agent")
            .add_plugin("Compute Instance Monitoring")
            .add_plugin("Custom Logs Monitoring")
            .build()
        )

    @classmethod
    def create_instance_pool_if_needed(cls, cmd: Digest) -> None:
        """ Marshals information for the OCI client call. """
        instance_pool_id = cmd.get_data('instance_pool_id')
        if instance_pool_id:
            return

        compartment_id = cmd.get_data('compartment_id', required=True)
        pool_name = cmd.get_node_pool_name()

        pool_size = cmd.get_shared_node_pool_size()
        node_shape = cmd.get_recipe_shape()
        node_boot_volume_size_in_gbs = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        subnet_id = settings.OKE_NODE_SUBNET_ID
        cmd.add_data('subnet_id', subnet_id)

        image_id = cmd.get_node_image_ocid()
        if image_id is None:
            raise ControlPlaneError(f' {cmd.get_uuid()} / Custom Image ID must be specified for Instance Pools.')
        
        availability_domain = cmd.get_recipe_availability_domain()
        if availability_domain is None:
            raise ControlPlaneError(f' {cmd.get_uuid()} / Availability domain required for instance pools')
        
        encoded_init = InstanceResources.build_userdata(cmd)
        agent_plugins = cls.configure_instance_agent()

        ssh_key = cmd.get_clean_recipe_ssh_key()
        logger.debug(ssh_key)

        is_ai_enterprise_enabled = cmd.is_recipe_nvaie_enabled()
        logger.debug(f"{is_ai_enterprise_enabled=}")

        response_data, instance_config_id = \
            OciComputeManagementDao.create_instance_pool(agent_config=agent_plugins,
                                                         b64_cloud_init=encoded_init,
                                                         node_pool_name=pool_name,
                                                         compartment_id=compartment_id,
                                                         node_shape=node_shape,
                                                         image_id=image_id,
                                                         availability_domain=availability_domain,
                                                         subnet_id=subnet_id,
                                                         node_pool_size=pool_size,
                                                         boot_volume_size_in_gbs=node_boot_volume_size_in_gbs,
                                                         ssh_key=ssh_key,
                                                         is_ai_enterprise_enabled=is_ai_enterprise_enabled)
        logger.debug(f'{type(response_data)}')
        logger.debug(f'instance_pool_create_request / {response_data}')
        cmd.add_data('instance_pool_id', response_data.id)
        cmd.add_data('instance_config_id', instance_config_id)
        return

    @classmethod
    def list_instances_in_pool(cls, cmd: Digest) -> None:
        instance_pool_id = cmd.get_data('instance_pool_id')
        if instance_pool_id is None:
            return
        compartment_id = cmd.get_recipe_compartment_id()
        instances = OciComputeManagementDao.list_instances_in_pool(compartment_id=compartment_id, instance_pool_id=instance_pool_id)
        logger.debug(f"{instances=}")
        return

    @classmethod
    def is_instance_pool_ready(cls, cmd: Digest) -> bool:
        instance_pool_id = cmd.get_data('instance_pool_id')
        if instance_pool_id is None:
            return False
        instance_pool = OciComputeManagementDao.get_instance_pool(instance_pool_id=instance_pool_id)
        state = instance_pool.lifecycle_state
        if state == "RUNNING":
            return True
        elif state in ["TERMINATED", "TERMINATING"]:
            raise ControlPlaneError(f' {cmd.get_uuid()} / Instance Pool Provisioning Failed. In Terminating State.')
        else:
            return False
    
    @classmethod
    def delete_instance_pool_if_needed(cls, cmd: Digest) -> None:
        instance_pool_id = cmd.get_data('instance_pool_id')
        if instance_pool_id is None:
            logger.warning(f"WARNING / {cmd.get_canonical_name()} / {cmd.get_uuid()} / instance_pool_id not found / ignoring")
            return
        OciComputeManagementDao.delete_instance_pool(instance_pool_id=instance_pool_id)
        return
    
    @classmethod
    def is_instance_pool_deleted(cls, cmd: Digest) -> bool:
        instance_pool_id = cmd.get_data('instance_pool_id')
        if instance_pool_id is None:
            return True
        
        try:
            instance_pool = OciComputeManagementDao.get_instance_pool(instance_pool_id=instance_pool_id)
            state = instance_pool.lifecycle_state
            if state == "TERMINATED":
                cmd.add_log(f'Instance Pool / deleted')
                response = True
            elif state == "TERMINATING":
                cmd.add_log(f'Instance Pool / deleting')
                response = False
            else:
                raise DecommissioningError(f'Instance Pool / unable to delete {instance_pool_id} / {state}')
        except OCINotFoundError as not_found:
            logger.warning(f'Instance Pool / is_instance_pool_deleted / instance pool not found / expected condition')
            response = True
        return response