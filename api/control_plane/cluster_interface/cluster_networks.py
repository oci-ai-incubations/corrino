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

class ClusterNetwork(object):
    """ Manages components and creation of cluster network given the recipe digest. """

    prefix = "Cluster Network"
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
    
    @classmethod
    def build_userdata(cls, cmd: Digest) -> str:
        """ Gets ca cert from yaml and server ip address private endpoint required
            for joining self-managed nodes to cluster.
        """
        cfg = cls.fetch_kube_config_yaml(cmd)
        clusters = cfg.get("clusters", None)
        # Length 0 or None
        if not clusters:
            raise ControlPlaneError(f' {cmd.get_uuid()} / {cls.prefix} / no clusters found in kubeconfig')

        cluster = clusters[0].get("cluster", None)
        if not cluster:
            raise ControlPlaneError(f' {cmd.get_uuid()} / {cls.prefix} / no cluster information found in kubeconfig')

        ca_cert_base64 = cluster.get("certificate-authority-data", None)
        if ca_cert_base64 is None:
            raise ControlPlaneError(f' {cmd.get_uuid()} / {cls.prefix} / unable to fetch ca certificate from kubeconfig')

        ca_pem = base64.b64decode(ca_cert_base64).decode("utf-8")
        api_server = cluster.get("server", None)
        if not api_server:
            raise ControlPlaneError(f' {cmd.get_uuid()} / {cls.prefix} / unable to fetch api server from kubeconfig')
        
        # parses https://10.0.0.0:1234
        server = IpAddrUtil.extract_ipv4(api_server)
        
        # Node labels must be applied in the bootstrap command
        canonical_name = cmd.get_canonical_name()
        node_labels = {cmd.k8s_identity_label_deployment: canonical_name,
                       cmd.k8s_selector_label_pool_shared_rdma: "true"}
        shared_pool_selector = cmd.get_shared_node_pool_selector()
        if shared_pool_selector:
            node_labels[cmd.k8s_selector_label_pool_shared_lvalue] = shared_pool_selector
        else:
            node_labels[cmd.k8s_selector_label_pool_shared_any_lvalue] = cmd.k8s_selector_label_pool_shared_any_rvalue
        additional_labels = cmd.get_recipe_node_labels()
        if additional_labels:
            node_labels.update(additional_labels)

        labels_string = " ".join(f"--label {k}={v}" for k, v in node_labels.items())
        kubernetes_version = KubernetesDao.get_kubernetes_version()

        # We are capturing the first KUBERNETES_VERSION_LENGTH characters in the kubernetes version as shown below
        # as this is used in the cloud init to install the correct software.
        # v1.31.1 for example - [v, 1, ., 3, 1, ., 1]
        kubernetes_version = kubernetes_version[:cls.KUBERNETES_VERSION_LENGTH]

        # Below is the cloud init script that will be passed to the cluster_network nodes.
        # This specifically joins self-managed nodes to the cluster. Cluster networks are treated
        # as self-managed nodes and joined to an existing OKE cluster:
        # https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengworkingwithselfmanagednodes.htm
        # To debug cloud-init scripts, go to one of the nodes and look at /var/log/cloud-init-output.log
        user_data = f"""#!/bin/bash

set -x

# write the CA cert in the correct place
mkdir -p /etc/kubernetes/
echo '{ca_pem}' > /etc/kubernetes/ca.crt
chmod 0644 /etc/kubernetes/ca.crt

# Add the API server to the correct place
mkdir -p /etc/oke/
echo '{server}' > /etc/oke/oke-apiserver
chmod 0644 /etc/oke/oke-apiserver

# Now, join the node(s) to oke
source /etc/os-release

kubernetes_version={kubernetes_version}
oke_package_version="${{kubernetes_version:1}}"
oke_package_repo_version="${{oke_package_version:0:4}}"
oke_package_name="oci-oke-node-all-$oke_package_version"
oke_package_repo="https://odx-oke.objectstorage.us-sanjose-1.oci.customer-oci.com/n/odx-oke/b/okn-repositories/o/prod/ubuntu-$VERSION_CODENAME/kubernetes-$oke_package_repo_version"

# Add OKE Ubuntu package repo
tee /etc/apt/sources.list.d/oke-node-client.sources <<EOF
Enabled: yes
Types: deb
URIs: https://odx-oke.objectstorage.us-sanjose-1.oci.customer-oci.com/n/odx-oke/b/okn-repositories/o/prod/ubuntu-$VERSION_CODENAME/kubernetes-$oke_package_repo_version
Suites: stable
Components: main
Trusted: yes
EOF

# Wait for apt lock and install the package
while fuser /var/{{lib/{{dpkg/{{lock,lock-frontend}},apt/lists}},cache/apt/archives}}/lock >/dev/null 2>&1; do
echo "Waiting for dpkg/apt lock"
sleep 1
done

apt-get -y update && apt-get -y install $oke_package_name

# OKE bootstrap
oke bootstrap {labels_string}

        """
        logger.debug("Cloud init:")
        logger.debug(f"{user_data}")
        encoded = base64.b64encode(user_data.encode("utf-8")).decode("utf-8")
        return encoded
    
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

        if not cmd.is_shared_pool_mode():
            raise ControlPlaneError(f' {cmd.get_uuid()} / is_recipe_shared_pool_mode / false')
        
        if not cmd.is_rdma_enabled():
            raise ControlPlaneError(f' {cmd.get_uuid()} / is_rdma_enabled / false')
        
        cluster_network_id = cmd.get_data('cluster_network_id')
        if cluster_network_id:
            return

        compartment_id = cmd.get_data('compartment_id', required=True)
        pool_name = cmd.get_node_pool_name()

        pool_size = cmd.get_shared_node_pool_size()
        node_shape = cmd.get_shared_node_pool_shape()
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
        
        encoded_init = cls.build_userdata(cmd)
        agent_plugins = cls.configure_instance_agent()

        ssh_key = cmd.get_clean_recipe_ssh_key()
        logger.debug(ssh_key)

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
                                                           ssh_key=ssh_key)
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

