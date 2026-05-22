# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
# ------------------------------------------------
#  Control Plane General Exceptions
# ------------------------------------------------


class ControlPlaneError(RuntimeError):
    pass


class CommandError(RuntimeError):
    pass


class CommandVersionNotSupportedError(RuntimeError):
    pass


class CommissioningError(RuntimeError):
    pass


class DecommissioningError(RuntimeError):
    pass


class APIError(RuntimeError):
    pass


# ------------------------------------------------
#  Ephemeral Conditions
# ------------------------------------------------


class ControlPlaneEphemeralError(RuntimeError):
    """
    This is a flow-of-control exception.
    """

    pass


class OCIConnectionTimeoutEphemeralError(RuntimeError):
    """
    This is a flow-of-control exception.
    """

    pass


class OCIConflictEphemeralError(ControlPlaneEphemeralError):
    """
    This is a flow-of-control exception.
    """

    pass


# ------------------------------------------------
# Permissible Dangling References
# ------------------------------------------------


class OCINotFoundError(RuntimeError):
    """
    This is a flow-of-control exception.
    """

    pass


# ------------------------------------------------
# Deployment Record Mutex
# ------------------------------------------------


class LeaseBusyError(RuntimeError):
    """
    This is a flow-of-control exception.
    """

    pass


class LeaseCollisionError(RuntimeError):
    """
    This is a flow-of-control exception.
    """

    pass


# ------------------------------------------------
# Recipe
# ------------------------------------------------


class RecipeError(RuntimeError):
    pass


class RecipeSchemaValidationError(RuntimeError):
    pass


# ------------------------------------------------
# Provisioning
# ------------------------------------------------


class ProvisioningError(RuntimeError):
    pass


class ProvisioningNoHostCapacityError(RuntimeError):
    """
    This is a flow-of-control exception.
    It signals when the nominated AD has no host capacity.
    """

    pass


class ProvisioningNoHostCapacityInRegionError(RuntimeError):
    """
    This is a flow-of-control exception.
    It signals when the region has no host capacity.
    """

    pass


class ProvisioningOCIServiceLimitError(RuntimeError):
    """
    This is raised when a service limit error is detected.
    """

    pass


class ProvisioningNoCapacityInAnyAvailDomainError(RuntimeError):
    """
    This is raised when no capacity exists an any of the ADs in the workspace region.
    """

    pass


class ProvisioningNodeShapeConfigError(RuntimeError):
    pass


# ------------------------------------------------
# Autoscaler Errors
# ------------------------------------------------
class UnknownClusterAutoscalerStatusError(RuntimeError):
    pass


class RequiresEnhancedClusterError(RuntimeError):
    pass


class InvalidProbeTypeError(RuntimeError):
    pass


# ------------------------------------------------
# Ray Cluster Errors
# ------------------------------------------------
class NodePoolNotLabeledProperlyError(RuntimeError):
    pass


class NodePoolNotReadyError(RuntimeError):
    pass


class NodePoolIdNotFoundError(RuntimeError):
    pass


# ------------------------------------------------
# Data Uploading Errors
# ------------------------------------------------
class DataUploadingFailedError(RuntimeError):
    pass


# ------------------------------------------------
# Deployment Group Errors
# ------------------------------------------------
class ExportingVariableError(RuntimeError):
    pass


class ExportHandlerNotFoundError(RuntimeError):
    pass
