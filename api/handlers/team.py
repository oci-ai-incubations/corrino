# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_deployment"
manifest_type = "deployment"
template_name = "team_clusterqueue_template.yaml"


class TeamMonitoringHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Monitoring runs forever -- return False to stay at this step
        """
        cmd.add_log("Team monitoring handler not implemented")
        # logger.debug(f'{cls.__name__}')
        # cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        # cmd.set_template_name(context_key=context, name=template_name)
        # ClusterInterface.monitor_manifest_health(cmd=cmd, context_key=context)
        return False
