# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


context = "recipe_cleanup"
manifest_type = "job"
template_name = "cleanup_job_template.yaml"


# ------------------------------------------------
# ------------------------------------------------


class StorageCollectionJobHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


# ------------------------------------------------
# ------------------------------------------------


class StorageCollectionMonitoringHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        # Monitor this deployment until cleanup job completes
        # stay at this step until cleanup job completes

        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        ClusterInterface.monitor_manifest_health(cmd=cmd, context_key=context)
        return ClusterInterface.is_manifest_job_completed(cmd=cmd, context_key=context)


# ------------------------------------------------
# ------------------------------------------------


class StorageCollectionJobDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)


# ------------------------------------------------
# ------------------------------------------------


# class RecipeCleanupJobDeploymentDeletionHandler(AbstractHandler):
#     """
#     """
#
#     @classmethod
#     def get_display_name(cls):
#         return context
#
#     @classmethod
#     def handle_step(cls, cmd: Digest):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=context, name=template_name)
#         return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
#
#
