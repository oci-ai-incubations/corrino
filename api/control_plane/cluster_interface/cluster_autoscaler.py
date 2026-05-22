# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""OKE Cluster-Autoscaler add-on lifecycle.

Node-pool autoscaling on OKE is delivered as a managed cluster add-on. The
add-on is a one-shot install per node pool — once configured with
``(min_nodes, max_nodes)`` it scales the pool automatically.

This module owns three steps of that lifecycle:

  - :meth:`ClusterAutoscalerAddon.is_enhanced_cluster` — preflight check.
    The autoscaler add-on is only available on ENHANCED OKE clusters.
  - :meth:`install_cluster_autoscaler_addon` — kick off an install (or
    update, or removal) work request. Records the work-request id on the
    Digest so we can poll it later.
  - :meth:`is_autoscaler_addon_complete` — poll the recorded work request
    and decide whether the install reached a terminal state.

All three are called from
:class:`api.handlers.node_autoscaling.NodePoolAutoScalingCommissionHandler`
and its decommission sibling. No internal state on the class — every call
re-fetches via OCI.
"""

import logging

from api.control_plane.digest import Digest
from api.exceptions import UnknownClusterAutoscalerStatusError
from api.sdk.oci_dao import OciContainerEngineDao

logger = logging.getLogger("control")


class ClusterAutoscalerAddon:
    """OKE Cluster-Autoscaler add-on install / poll / preflight."""

    @classmethod
    def is_enhanced_cluster(cls, cmd: Digest) -> bool:
        """The autoscaler add-on is only available for ENHANCED OKE clusters."""
        oke_cluster_id = cmd.get_data("oke_cluster_id", required=True)
        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)
        logger.debug(f"{cluster.type=}")
        return cluster.type == "ENHANCED_CLUSTER"

    @classmethod
    def install_cluster_autoscaler_addon(cls, cmd: Digest) -> None:
        """Submit a work request to install / update / remove the autoscaler add-on.

        Idempotent: a previously-recorded work-request id short-circuits.
        ``remove_policy`` is derived from the Digest's directive — same code
        path serves both commission and decommission flows.
        """
        request_id = cmd.get_data("cluster_autoscaler_install_request_id")
        if request_id:
            return

        oke_cluster_id = cmd.get_data("oke_cluster_id", required=True)
        node_pool_id = cmd.get_data("node_pool_id", required=True)
        min_nodes = cmd.get_internals().get("min_nodes")
        max_nodes = cmd.get_internals().get("max_nodes")
        remove_policy = cmd.is_directive_decommission()
        logger.debug(f"Decommission addon: {remove_policy}")
        work_request = OciContainerEngineDao.install_autoscaler_addon(
            cluster_id=oke_cluster_id,
            node_pool_id=node_pool_id,
            min_nodes=min_nodes,
            max_nodes=max_nodes,
            remove_policy=remove_policy,
        )
        logger.debug(f"cluster_autoscaler_install_request / {work_request}")
        cmd.add_data("cluster_autoscaler_install_request_id", work_request.id)

    @classmethod
    def is_autoscaler_addon_complete(cls, cmd: Digest) -> bool:
        """Poll the install work request; return True iff it has finished.

        ``CREATED`` / ``UPDATED`` / ``DELETED`` are the terminal states.
        ``IN_PROGRESS`` means keep polling. Any other status raises so the
        background processor can surface the failure to the user.
        """
        work_request_id = cmd.get_data("cluster_autoscaler_install_request_id", required=True)
        work_request = OciContainerEngineDao.get_oke_work_request(work_request_id)
        resources = work_request.resources
        status = ""
        for d in resources:
            identifier = d.identifier
            if identifier != "ClusterAutoscaler":
                continue
            status = d.action_type
        logger.debug(f"cluster_autoscaler_install_request_status / {status}")

        if status == "IN_PROGRESS":
            return False
        elif status in ["CREATED", "UPDATED", "DELETED"]:
            return True
        else:
            raise UnknownClusterAutoscalerStatusError(f"Addon ClusterAutoscaler / unknown status / {status}")
