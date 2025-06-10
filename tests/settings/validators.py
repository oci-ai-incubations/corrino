"""
Validator mocking utilities.

Contains mock classes for Django validators and related utilities.
"""


class MockDigest:
    """Enhanced mock for Digest class to handle recipe mode properly"""
    
    # Class constants that might be referenced
    recipe_key_recipe_mode_team = "team"
    recipe_key_recipe_mode_service = "service"
    
    def __init__(self, recipe_mode="service"):
        self._recipe_mode = recipe_mode
        self.validation_errors = []
    
    def get_recipe_mode(self):
        return self._recipe_mode
    
    def is_team_mode(self):
        return self._recipe_mode == self.recipe_key_recipe_mode_team
    
    def get_validation_errors(self):
        return self.validation_errors
    
    def log_validation_error(self, error):
        self.validation_errors.append(error)
    
    def is_validation_errors_detected(self):
        return len(self.validation_errors) > 0


class MockDedicatedNodePoolValidator:
    """Mock DedicatedNodePoolValidator that respects skip flags"""
    
    prefix = "Dedicated Node Pool Validator"
    
    @classmethod
    def validate(cls, cmd):
        """Mock validate method that checks skip flags"""
        # Check skip conditions like the real validator should
        if hasattr(cmd, 'is_recipe_skipping_capacity_validation') and cmd.is_recipe_skipping_capacity_validation():
            return
        if hasattr(cmd, 'is_recipe_skipping_quota_validation') and cmd.is_recipe_skipping_quota_validation():
            return
        if hasattr(cmd, 'is_shared_pool_mode') and cmd.is_shared_pool_mode():
            return
        if hasattr(cmd, 'is_update_mode') and cmd.is_update_mode():
            return
        if hasattr(cmd, 'is_recipe_using_shared_node_pool') and cmd.is_recipe_using_shared_node_pool():
            return
            
        # If we get here, do the actual validation (but in a mock way)
        # Only validate if we have a shape name
        shape_name = None
        if hasattr(cmd, 'get_recipe_shape'):
            shape_name = cmd.get_recipe_shape()
            
        if shape_name is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} is incorrectly specified or is otherwise unavailable in your tenancy") 