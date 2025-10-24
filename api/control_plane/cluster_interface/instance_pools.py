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
        """ Creates an instance pool if needed. """
        pass