# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")


class MigConfigCommissionHandler(AbstractHandler):
    """Retries are ugly, but required here due to how gpu-operator handles
    mig configuration. Configuration success is tracked by a label, 'mig.config.state'
    which updates asynchronously, and is usually delayed so on the first pass it is
    common for the handler to see the previous mig state. If the previous state was
    failure, there is no reliable way to determine if this was from the current or
    previous run. In testing, I have never seen this step retry more than once.
    Consider moving to Digest as a tunable configuration if this becomes a QoL
    situation.
    """

    retries = 10

    @classmethod
    def get_display_name(cls):
        return "Mig Config"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        # Skip if not enabled.
        logger.debug(f"{cls.retries=}")
        if cmd.is_mig_config_enabled() is False:
            return True
        try:
            while cls.retries > 0:
                mig_config_complete, was_fail = ClusterInterface.check_mig_status(cmd, retries=cls.retries)

                if mig_config_complete:
                    cmd.add_log("Mig Config / Applied Successfully")
                    return True

                cmd.add_log("Mig Config / not ready / waiting")
                if was_fail:
                    cls.retries -= 1
                return False
        except ControlPlaneError:
            cmd.log_error("Mig Config / Failed to apply / Check kubectl logs.")
