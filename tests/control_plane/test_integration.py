import logging
from unittest import TestCase

from api.control_plane.digest import Digest
from api.control_plane.validator.team_validator import TeamValidator
from api.control_plane.validator.rdma_validator import RdmaValidator
from api.control_plane.validator.api_contract_validator import ApiContractValidator

logger = logging.getLogger("control")


class TeamValidatorTests(TestCase):

    def test_valid_team_object(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "team": {
                "team_name": "test-team",
                "priority_threshold": 100,
                "quotas": [
                    {
                        "shape_name": "VM.Standard2.1",
                        "cpu_nominal_quota": 4,
                        "cpu_borrowing_limit": 8,
                        "cpu_lending_limit": 2,
                        "mem_nominal_quota": 16,
                        "mem_borrowing_limit": 32,
                        "mem_lending_limit": 8,
                        "gpu_nominal_quota": 1,
                        "gpu_borrowing_limit": 2,
                        "gpu_lending_limit": 0
                    }
                ]
            }
        })
        
        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_team_object_missing_team_name(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "team": {
                # Missing team_name
                "priority_threshold": 100,
                "quotas": [
                    {
                        "shape_name": "VM.Standard2.1",
                        "cpu_nominal_quota": 4,
                        "cpu_borrowing_limit": 8,
                        "cpu_lending_limit": 2,
                        "mem_nominal_quota": 16,
                        "mem_borrowing_limit": 32,
                        "mem_lending_limit": 8,
                        "gpu_nominal_quota": 1,
                        "gpu_borrowing_limit": 2,
                        "gpu_lending_limit": 0
                    }
                ]
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("team_name is not present" in error for error in errors))

    def test_invalid_team_object_missing_priority_threshold(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "team": {
                "team_name": "test-team",
                # Missing priority_threshold
                "quotas": [
                    {
                        "shape_name": "VM.Standard2.1",
                        "cpu_nominal_quota": 4,
                        "cpu_borrowing_limit": 8,
                        "cpu_lending_limit": 2,
                        "mem_nominal_quota": 16,
                        "mem_borrowing_limit": 32,
                        "mem_lending_limit": 8,
                        "gpu_nominal_quota": 1,
                        "gpu_borrowing_limit": 2,
                        "gpu_lending_limit": 0
                    }
                ]
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("priority_threshold is not present" in error for error in errors))

    def test_invalid_team_object_missing_quotas(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "team": {
                "team_name": "test-team",
                "priority_threshold": 100
                # Missing quotas
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("quotas is not present" in error for error in errors))

    def test_invalid_team_quota_missing_fields(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "team": {
                "team_name": "test-team",
                "priority_threshold": 100,
                "quotas": [
                    {
                        "shape_name": "VM.Standard2.1",
                        "cpu_nominal_quota": 4,
                        # Missing cpu_borrowing_limit
                        "cpu_lending_limit": 2,
                        "mem_nominal_quota": 16,
                        "mem_borrowing_limit": 32,
                        "mem_lending_limit": 8,
                        "gpu_nominal_quota": 1,
                        "gpu_borrowing_limit": 2,
                        "gpu_lending_limit": 0
                    }
                ]
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("cpu_borrowing_limit is not present" in error for error in errors))

    def test_valid_team_info(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job", # Not team mode, but using team info
            "recipe_team_info": {
                "team_name": "test-team"
            },
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_container_cpu_count": 4,
            "recipe_container_memory_size": 16,
            "recipe_nvidia_gpu_count": 1
        })
        
        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_team_info_missing_team_name(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job", 
            "recipe_team_info": {
                # Missing team_name
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("team_name is not present" in error for error in errors))

    def test_check_quota_method(self):
        """Test the check_quota method directly"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        
        # Test invalid quota
        invalid_quota = {
            "shape_name": "VM.Standard2.1",
            # Missing other required fields
        }
        
        TeamValidator.check_quota(cmd, invalid_quota)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(len(errors) > 0)
        
    def test_check_team_object_method(self):
        """Test the check_team_object method directly"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        
        # Invalid team object (missing quotas)
        team_object = {
            "team_name": "test-team",
            "priority_threshold": 100
            # Missing quotas
        }
        
        TeamValidator.check_team_object(cmd, team_object)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("quotas is not present" in error for error in errors))

    def test_invalid_team_info_not_job_mode(self):
        """Test that team_info can only be used with job mode recipes"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",  # Not job mode
            "recipe_team_info": {
                "team_name": "test-team"
            }
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("only job mode recipes can use team_info" in error for error in errors))

    def test_invalid_team_info_missing_resource_specs(self):
        """Test that resource specifications are required with team_info"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "recipe_team_info": {
                "team_name": "test-team"
            }
            # Missing resource specs
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Check for all three resource specification error messages
        self.assertTrue(any("recipe_container_cpu_count must be specified" in error for error in errors))
        self.assertTrue(any("recipe_container_memory_size must be specified" in error for error in errors))
        self.assertTrue(any("recipe_nvidia_gpu_count must be specified" in error for error in errors))

    def test_invalid_team_info_unsupported_shape(self):
        """Test that the shape must be in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "recipe_team_info": {
                "team_name": "test-team"
            },
            "recipe_node_shape": "UNSUPPORTED_SHAPE",  # Not in the mapping
            "recipe_container_cpu_count": 4,
            "recipe_container_memory_size": 16,
            "recipe_nvidia_gpu_count": 1
        })
        
        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("shape UNSUPPORTED_SHAPE is not supported for team scheduling" in error for error in errors))

    def test_valid_team_info_complete(self):
        """Test a valid job with team_info and all required fields"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "recipe_team_info": {
                "team_name": "test-team"
            },
            "recipe_node_shape": "VM.GPU.A10.1",  # Valid shape from mapping
            "recipe_container_cpu_count": 4,
            "recipe_container_memory_size": 16,
            "recipe_nvidia_gpu_count": 1
        })
        
        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)


class TeamValidatorIntegrationTests(TestCase):
    """Tests that verify TeamValidator is properly integrated into ApiContractValidator"""

    def test_team_validator_integration(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Create a recipe with invalid team info (missing team_name)
        recipe = {
            "recipe_id": "integration-test",
            "recipe_mode": "job",
            "deployment_name": "Team Validator Integration Test",
            "recipe_image_uri": "iad.ocir.io/example/test:latest",
            "recipe_container_memory_size": 16,
            "recipe_container_cpu_count": 4,
            "recipe_node_shape": "VM.GPU.A10.1",  # Add shape to avoid DedicatedNodePoolValidator errors
            "recipe_nvidia_gpu_count": 1,         # Add GPU count for GPU shape
            "recipe_node_boot_volume_size_in_gbs": 200,  # Add boot volume size for GPU nodes
            "recipe_ephemeral_storage_size": 50,   # Add ephemeral storage size
            "skip_capacity_validation": True,  # Skip other validations
            "skip_quota_validation": True,     # Skip other validations
            "recipe_team_info": {
                # Missing team_name - should be caught by TeamValidator
            }
        }

        # Run through ApiContractValidator
        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Verify TeamValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Look for the specific error message from TeamValidator
        team_validator_ran = any("Team Validator / team_name is not present" in error for error in errors)
        self.assertTrue(team_validator_ran, 
                         "TeamValidator does not appear to have run during validation")
        
        # The main goal is to verify TeamValidator runs and detects its errors
        # We expect other validators might also run and find issues, but that's okay
        # The important thing is that TeamValidator was invoked and found the team_name issue
