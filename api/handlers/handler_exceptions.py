

class ControlPlaneError(RuntimeError):
    pass

class CommandError(RuntimeError):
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

