

class ControlPlaneError(RuntimeError):
    pass

class CommandVersionNotSupportedError(RuntimeError):
    pass

class ControlPlaneEphemeralError(RuntimeError):
    pass

class OCINotFoundError(RuntimeError):
    pass

class CommandError(RuntimeError):
    pass

class LeaseBusyError(RuntimeError):
    pass

class LeaseCollisionError(RuntimeError):
    pass

class RecipeError(RuntimeError):
    pass

class RecipeSchemaValidationError(RuntimeError):
    pass

class ProvisioningError(RuntimeError):
    pass

class ProvisioningNoHostCapacityError(RuntimeError):
    """
    This is a flow-of-control exception.
    It signals when the nominated AD has no host capacity
    """
    pass

class ProvisioningOCIServiceLimitError(RuntimeError):
    """
    This is raised when a service limit error is detected.
    """
    pass

class ProvisioningNoCapacityInAnyAvailDomainError(RuntimeError):
    pass

class ProvisioningNodeShapeConfigError(RuntimeError):
    pass


class CommissioningError(RuntimeError):
    pass

class DecommissioningError(RuntimeError):
    pass

class APIError(RuntimeError):
    pass
