# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment


class LoadBalancingHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "cross-recipe load balancing"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        pass


class LoadBalancingDecommissionHandler(AbstractHandler):
    """ """

    @classmethod
    def get_display_name(cls):
        return "cross-recipe load balancing"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        pass
