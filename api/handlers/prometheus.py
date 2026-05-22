# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = "recipe_prometheus"
manifest_type = "deployment"


class PrometheusCommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        logger.debug(f"{cmd.is_prometheus_enabled()=}")
        if not cmd.is_prometheus_enabled():
            return True

        logger.debug("Updating Prometheus")
        try:
            ClusterInterface.update_prometheus_configmap(cmd)
        except Exception as e:
            logger.error(f"Error updating Prometheus configmap: {e}")
        return True


class PrometheusDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        if not cmd.is_prometheus_enabled():
            return True
        try:
            ClusterInterface.update_prometheus_configmap(cmd, remove=True)
        except Exception as e:
            logger.error(f"Error updating Prometheus configmap: {e}")
        return True
