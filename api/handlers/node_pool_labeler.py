# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class NodePoolLabelerCommissionHandler(AbstractHandler):
    @classmethod
    def get_display_name(cls):
        return "Node Pool Labeler"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        # This will never be the case when node labeling is moved out of node
        # provisioning.
        if cmd.get_internal_node_labels() is None:
            return True

        success = ClusterInterface.apply_node_labels(cmd)
        if not success:
            logger.error("Node Labels / Apply failed / continuing.")
        logger.info("Node Labels / Apply success.")
        return success
