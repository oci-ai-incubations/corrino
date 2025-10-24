import base64
import logging
from typing import List

from oci.core.models import InstanceConfigurationLaunchInstanceAgentConfigDetails


from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError, DecommissioningError, OCINotFoundError
from api.sdk.oci_dao import OciContainerEngineDao, OciComputeManagementDao
from api.sdk.k8s_dao import KubernetesDao
from .instance_agent_config import InstanceAgentConfigBuilder
from project import settings
from utils.utils_yaml import YamlUtil
from utils.utils_ip_addr import IpAddrUtil

logger = logging.getLogger("control")

class InstanceResources(object):
    """ Manages components and creation of instance resources given the recipe digest. """

    prefix = "Instance Resources"
    KUBERNETES_VERSION_LENGTH = 7

    @classmethod
    def fetch_kube_config_yaml(cls, cmd: Digest) -> dict:
        """ Gets text from resp.data """
        try:
            resp = OciContainerEngineDao.create_kubeconfig(
                cluster_id=settings.OKE_CLUSTER_ID,
            )
            return YamlUtil.load_yaml(resp.text)
        except Exception as e:
            raise ControlPlaneError(f' {cmd.get_uuid()} / {cls.prefix} / failed to fetch config. {e}')