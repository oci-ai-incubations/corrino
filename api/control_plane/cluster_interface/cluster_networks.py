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

class ClusterNetwork(object):
    """ Manages components and creation of cluster network given the recipe digest. """
    
    prefix = "Cluster Network"
    
    @classmethod
    def configure_instance_agent(cls) -> List[InstanceConfigurationLaunchInstanceAgentConfigDetails]:
        """ Builds instance agent plugins for cluster networks. """
        return (
            InstanceAgentConfigBuilder()
            .add_plugin("Management Agent")
            .add_plugin("Compute HPC RDMA Authentication")
            .add_plugin("Compute HPC RDMA Auto-Configuration")
            .add_plugin("Compute RDMA GPU Monitoring")
            .add_plugin("Compute Instance Monitoring")
            .add_plugin("Custom Logs Monitoring")
            .build()
        )
    
    @classmethod
    def create_cluster_network_if_needed(cls, cmd: Digest) -> None:
        """
        Marshals information for the OCI client call.
        """

        #if not cmd.is_shared_pool_mode():
        #    raise ControlPlaneError(f' {cmd.get_uuid()} / is_recipe_shared_pool_mode / false')
        
        #if not cmd.is_rdma_enabled():
        #    raise ControlPlaneError(f' {cmd.get_uuid()} / is_rdma_enabled / false')
        
        cluster_network_id = cmd.get_data('cluster_network_id')
        if cluster_network_id:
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
            raise ControlPlaneError(f' {cmd.get_uuid()} / Custom Image ID must be specified for Cluster Networks.')

        cmd.add_data('image_id', image_id)
        
        availability_domain = cmd.get_recipe_availability_domain()

        if availability_domain is None:
            raise ControlPlaneError(f' {cmd.get_uuid()} / Availability domain required for rdma clusters')
        
        encoded_init = InstanceResources.build_userdata(cmd)
        agent_plugins = cls.configure_instance_agent()

        ssh_key = cmd.get_clean_recipe_ssh_key()
        logger.debug(ssh_key)

        is_ai_enterprise_enabled = cmd.is_recipe_nvaie_enabled()

        response_data, instance_config_id = \
            OciComputeManagementDao.create_cluster_network(agent_config=agent_plugins,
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
        logger.debug(f'cluster_network_create_request / {response_data}')
        cmd.add_data('cluster_network_id', response_data.id)
        cmd.add_data('instance_config_id', instance_config_id)
        return
    
    @classmethod
    def is_cluster_network_ready(cls, cmd: Digest) -> bool:
        cluster_network_id = cmd.get_data('cluster_network_id')
        
        if not cluster_network_id:
            return False
        
        cluster_network = OciComputeManagementDao.get_cluster_network(cluster_network_id=cluster_network_id)
        state = cluster_network.lifecycle_state
        #https://docs.oracle.com/en-us/iaas/tools/python/2.152.1/api/core/models/oci.core.models.ClusterNetwork.html
        if state == "RUNNING":
            return True
        elif state in ["TERMINATED", "TERMINATING"]:
            raise ControlPlaneError(f' {cmd.get_uuid()} / Cluster Network Provisioning Failed. In Terminating State.')
        else:
            return False

    @classmethod
    def delete_cluster_network_if_needed(cls, cmd: Digest) -> None:

        cluster_network_id = cmd.get_data('cluster_network_id')
        if not cluster_network_id:
            logger.warning(f"WARNING / {cmd.get_canonical_name()} / {cmd.get_uuid()} / cluster_network_id not found / ignoring")
            return
        OciComputeManagementDao.delete_cluster_network(cluster_network_id=cluster_network_id)

    @classmethod
    def is_cluster_network_deleted(cls, cmd: Digest) -> bool:
        cluster_network_id = cmd.get_data('cluster_network_id')
        if cluster_network_id is None:
            return True
        
        try:
            cluster_network = OciComputeManagementDao.get_cluster_network(cluster_network_id=cluster_network_id)
            state = cluster_network.lifecycle_state

            if state == "TERMINATED":
                cmd.add_log(f'Cluster Network / deleted')
                response = True
            
            elif state == "TERMINATING":
                cmd.add_log(f'Cluster Network / deleting')
                response = False
            
            else:
                raise DecommissioningError(f'Cluster Network / unable to delete {cluster_network_id} / {state}')
        except OCINotFoundError as not_found:
            logger.warning(f'Cluster Network / is_cluster_network_deleted / cluster network not found / expected condition')
            response = True
        
        return response

    @classmethod
    def delete_instance_configuration_if_needed(cls, cmd: Digest) -> None:
        instance_config_id = cmd.get_data('instance_config_id')
        if not instance_config_id:
            logger.warning(f"WARNING / {cmd.get_canonical_name()} / {cmd.get_uuid()} / instance_configuration not found / ignoring")
            return
        OciComputeManagementDao.delete_instance_configuration(instance_configuration_id=instance_config_id)
