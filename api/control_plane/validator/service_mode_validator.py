# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class ServiceModeValidator(AbstractValidator):
    prefix = "Service Mode Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not cmd.is_service_mode():
            return

        cls.check_service_compatibility(cmd=cmd)
        cls.check_properties_required(cmd=cmd)
        cls.check_properties_excluded(cmd=cmd)
        cls.check_ingress_fqdn_resolves_to_pubic_ip(cmd=cmd)
        cls.check_ingress_fqdn_not_overlapping(cmd=cmd)
        cls.check_shared_node_pool_dependencies(cmd=cmd)
        cls.check_shared_node_pool_dependency_availability_status(cmd=cmd)

    @classmethod
    def check_service_compatibility(cls, cmd: Digest):
        pass

    @classmethod
    def check_properties_required(cls, cmd: Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd: Digest):
        pass

    @classmethod
    def check_ingress_fqdn_resolves_to_pubic_ip(cls, cmd: Digest):
        pass

    @classmethod
    def check_ingress_fqdn_not_overlapping(cls, cmd: Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependencies(cls, cmd: Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependency_availability_status(cls, cmd: Digest):
        pass
