# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_pvc"
manifest_type = "deployment"
template_name = "recipe_pvc_template.yaml"


class RecipePVCCommissionHandler(AbstractHandler):
    """
    Handler for creating Persistent Volume Claims (PVCs) for stateful workloads.
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe PVC"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Create PVCs if the recipe declares any.
        """
        logger.debug("RecipePVCCommissionHandler / handling step")

        # Only process if recipe has PVCs
        pvcs = cmd.get_recipe_pvcs_list()
        if not pvcs or len(pvcs) == 0:
            logger.debug("RecipePVCCommissionHandler / no PVCs declared / skipping")
            return True

        cmd.add_log(f"RecipePVCCommissionHandler / processing {len(pvcs)} PVC(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class RecipePVCDecommissionHandler(AbstractHandler):
    """
    Handler for deleting Persistent Volume Claims (PVCs).
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe PVC"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Delete PVCs if they were created, unless marked to retain.
        """
        logger.debug("RecipePVCDecommissionHandler / handling step")

        # Only process if recipe had PVCs
        pvcs = cmd.get_recipe_pvcs_list()
        if not pvcs or len(pvcs) == 0:
            logger.debug("RecipePVCDecommissionHandler / no PVCs to delete / skipping")
            return True

        # Check if all PVCs should be retained (object-level flag)
        should_retain = cmd.should_retain_pvcs_after_undeploy()

        if should_retain:
            cmd.add_log(f"RecipePVCDecommissionHandler / all {len(pvcs)} PVC(s) marked to retain / skipping deletion")
            return True

        # Delete all PVCs
        cmd.add_log(f"RecipePVCDecommissionHandler / deleting {len(pvcs)} PVC(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
