import base64
import logging
import re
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
    """Manages components and creation of instance resources given the recipe digest."""

    prefix = "Instance Resources"
    KUBERNETES_VERSION_PATTERN = re.compile(r"^v\d+\.\d+\.\d+$")

    @classmethod
    def fetch_kube_config_yaml(cls, cmd: Digest) -> dict:
        """Gets text from resp.data"""
        try:
            resp = OciContainerEngineDao.create_kubeconfig(
                cluster_id=settings.OKE_CLUSTER_ID,
            )
            return YamlUtil.load_yaml(resp.text)
        except Exception as e:
            raise ControlPlaneError(f" {cmd.get_uuid()} / {cls.prefix} / failed to fetch config. {e}")

    @classmethod
    def build_userdata(cls, cmd: Digest) -> str:
        """Gets ca cert from yaml and server ip address private endpoint required
        for joining self-managed nodes to cluster.
        """
        cfg = cls.fetch_kube_config_yaml(cmd)
        clusters = cfg.get("clusters", None)
        # Length 0 or None
        if not clusters:
            raise ControlPlaneError(f" {cmd.get_uuid()} / {cls.prefix} / no clusters found in kubeconfig")

        cluster = clusters[0].get("cluster", None)
        if not cluster:
            raise ControlPlaneError(f" {cmd.get_uuid()} / {cls.prefix} / no cluster information found in kubeconfig")

        ca_cert_base64 = cluster.get("certificate-authority-data", None)
        if ca_cert_base64 is None:
            raise ControlPlaneError(
                f" {cmd.get_uuid()} / {cls.prefix} / unable to fetch ca certificate from kubeconfig"
            )

        ca_pem = base64.b64decode(ca_cert_base64).decode("utf-8")
        api_server = cluster.get("server", None)
        if not api_server:
            raise ControlPlaneError(f" {cmd.get_uuid()} / {cls.prefix} / unable to fetch api server from kubeconfig")

        # parses https://10.0.0.0:1234
        server = IpAddrUtil.extract_ipv4(api_server)

        # Node labels must be applied in the bootstrap command
        canonical_name = cmd.get_canonical_name()
        node_labels = {
            cmd.k8s_identity_label_deployment: canonical_name,
            cmd.k8s_selector_label_pool_shared_rdma: "true",
        }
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

        if not kubernetes_version or not cls.KUBERNETES_VERSION_PATTERN.match(kubernetes_version):
            raise ControlPlaneError(
                f" {cmd.get_uuid()} / {cls.prefix} / invalid kubernetes version: {kubernetes_version}"
            )

        # Below is the cloud init script that will be passed to the cluster_network nodes.
        # This specifically joins self-managed nodes to the cluster. Cluster networks are treated
        # as self-managed nodes and joined to an existing OKE cluster:
        # https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengworkingwithselfmanagednodes.htm
        # To debug cloud-init scripts, go to one of the nodes and look at /var/log/cloud-init-output.log
        user_data = f"""#!/bin/bash

set -x
shopt -s nullglob

# Build and mount nvme
level=0
pattern="/dev/nvme*n1"
mount_primary="/mnt/nvme"
mount_extra=(/var/lib/{{containers,kubelet,logs/pods}})
md_device="/dev/md/0"

# Enumerate NVMe devices, exit if absent
devices=($pattern)
if [ ${{#devices[@]}} -eq 0 ]; then
  echo "No NVMe devices" >&2
  exit 0
fi

count=${{#devices[@]}}; bs=4; chunk=256
stride=$((chunk/bs)) # chunk size / block size
eff_count=$count # $level == 0

# Adding this in case we want to allow users to specify the RAID level. Right now, hard-coded to 0.
if [[ $level == 10 ]]; then eff_count=$((count/2)); fi
if [[ $level == 5 ]]; then eff_count=$((count-1)); fi
if [[ $level == 6 ]]; then eff_count=$((count-2)); fi
stripe=$((eff_count*stride)) # number of data disks * stride

echo -e "Creating RAID${{level}} filesystem mounted under ${{mount_primary}} with $count devices:\n  ${{devices[*]}}" >&2
echo -e "Filesystem options:\n  eff_count=$eff_count; chunk=${{chunk}}K; bs=${{bs}}K; stride=$stride; stripe-width=${{stripe}}" >&2
shopt -u nullglob; seen_arrays=(/dev/md/*); device=${{seen_arrays[0]}}

if [ ! -e "$md_device" ]; then
  echo "y" | mdadm --create "$md_device" --level="$level" --chunk=$chunk --force --raid-devices="$count" "${{devices[@]}}"
  dd if=/dev/zero of="$md_device" bs=${{bs}}K count=128
else
  echo "$md_device already initialized" >&2
fi

if ! tune2fs -l "$md_device" &>/dev/null; then
  echo "Formatting '$md_device'" >&2
  mkfs.ext4 -I 512 -b $((bs*1024)) -E stride=${{stride}},stripe-width=${{stripe}} -O dir_index -m 1 -F "$md_device"
else
  echo "$md_device already formatted" >&2
fi

mkdir -m 0755 -p "$mount_primary" "${{mount_extra[@]}}"
dev_uuid=$(blkid -s UUID -o value "${{md_device}}")
mount_unit_name="$(systemd-escape --path --suffix=mount "${{mount_primary}}")"
cat > "/etc/systemd/system/${{mount_unit_name}}" << EOF
    [Unit]
    Description=Mount local NVMe RAID for OKE
    [Mount]
    What=UUID=${{dev_uuid}}
    Where=${{mount_primary}}
    Type=ext4
    Options=defaults,noatime
    [Install]
    WantedBy=multi-user.target
EOF
  systemd-analyze verify "${{mount_unit_name}}"
  systemctl enable "${{mount_unit_name}}" --now

for mount in "${{mount_extra[@]}}"; do
  name=$(basename "$mount")
  array_mount_point_name="$mount_primary/$name"
  mkdir -m 0755 -p "$mount_primary/$name"
  mount_unit_name="$(systemd-escape --path --suffix=mount "${{mount}}")"
  cat > "/etc/systemd/system/${{mount_unit_name}}" << EOF
      [Unit]
      Description=Mount ${{name}} on OKE NVMe RAID
      [Mount]
      What=${{array_mount_point_name}}
      Where=${{mount}}
      Type=none
      Options=bind
      [Install]
      WantedBy=multi-user.target
EOF
    systemd-analyze verify "${{mount_unit_name}}"
    systemctl enable "${{mount_unit_name}}" --now  
done

mdadm --detail --scan --verbose >> /etc/mdadm/mdadm.conf

update-initramfs -u

####### END OF RAID LOGIC #######

####### START OF k8s setup #######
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
    def delete_instance_configuration_if_needed(cls, cmd: Digest) -> None:
        instance_config_id = cmd.get_data("instance_config_id")
        if not instance_config_id:
            logger.warning(
                f"WARNING / {cmd.get_canonical_name()} / {cmd.get_uuid()} / instance_configuration not found / ignoring"
            )
            return
        OciComputeManagementDao.delete_instance_configuration(instance_configuration_id=instance_config_id)
        return
