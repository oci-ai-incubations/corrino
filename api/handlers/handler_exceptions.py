

class ControlPlaneError(RuntimeError):
    pass

class CommandError(RuntimeError):
    pass

class LeaseBusyError(RuntimeError):
    pass

class LeaseCollisionError(RuntimeError):
    pass

class RecipeError(RuntimeError):
    pass

class ProvisioningError(RuntimeError):
    pass

class CommissioningError(RuntimeError):
    pass

class DecommissioningError(RuntimeError):
    pass

class APIError(RuntimeError):
    pass

