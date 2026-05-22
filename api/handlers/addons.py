# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "addons"
manifest_type = "deployment"
template_name = "addon_template.yaml"

# ------------------------------------------------
# ------------------------------------------------


class AddonHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if True:
            logger.debug("Addons / disabled")
            return True

        # # logger.debug(f'{cls.__name__}')
        # cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        # cmd.set_template_name(context_key=context, name=template_name)
        # return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class AddonDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if True:
            logger.debug("Addons / disabled")
            return True

        # # logger.debug(f'{cls.__name__}')
        # cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        # cmd.set_template_name(context_key=context, name=template_name)
        # return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
