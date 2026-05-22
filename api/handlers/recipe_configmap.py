# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_configmap"
manifest_type = "deployment"
template_name = "recipe_configmap_template.yaml"


class RecipeConfigMapCommissionHandler(AbstractHandler):
    """
    Handler for creating ConfigMaps for recipe deployments.
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe ConfigMap"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Create ConfigMaps if the recipe declares any.
        """
        logger.debug("RecipeConfigMapCommissionHandler / handling step")

        # Only process if recipe has ConfigMaps
        configmaps = cmd.get_recipe_configmaps_list()
        if not configmaps or len(configmaps) == 0:
            logger.debug("RecipeConfigMapCommissionHandler / no ConfigMaps declared / skipping")
            return True

        cmd.add_log(f"RecipeConfigMapCommissionHandler / processing {len(configmaps)} ConfigMap(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class RecipeConfigMapDecommissionHandler(AbstractHandler):
    """
    Handler for deleting ConfigMaps.
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe ConfigMap"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Delete ConfigMaps if they were created.
        """
        logger.debug("RecipeConfigMapDecommissionHandler / handling step")

        # Only process if recipe had ConfigMaps
        configmaps = cmd.get_recipe_configmaps_list()
        if not configmaps or len(configmaps) == 0:
            logger.debug("RecipeConfigMapDecommissionHandler / no ConfigMaps to delete / skipping")
            return True

        cmd.add_log(f"RecipeConfigMapDecommissionHandler / deleting {len(configmaps)} ConfigMap(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
