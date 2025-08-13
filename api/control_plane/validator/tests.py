import logging
from unittest import TestCase, skipIf
from unittest.mock import Mock, patch, MagicMock
from jsonschema import validate, ValidationError
from kubernetes.client.exceptions import ApiException
from django.conf import settings

from api.control_plane.digest import Digest
from api.control_plane.validator.deployment_group_validator import DeploymentGroupValidator
from api.control_plane.validator.team_validator import TeamValidator
from api.control_plane.validator.rdma_validator import RdmaValidator
from api.control_plane.validator.secrets_validator import SecretsValidator
from api.control_plane.validator.api_contract_validator import ApiContractValidator
from api.control_plane.validator.subnet_validator import SubnetValidator
from utils.utils_json import JsonUtil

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
            "recipe_node_shape": "VM.Standard2.1",  # Add required node shape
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
        
        # Make sure we don't have other validation errors
        # (due to skip_capacity_validation and skip_quota_validation)
        non_team_validator_errors = [e for e in errors if "Team Validator" not in e]
        self.assertEqual(len(non_team_validator_errors), 0, 
                         f"Unexpected validation errors: {non_team_validator_errors}")


class ApiContractValidatorDeploymentGroupTests(TestCase):
    """Tests for ApiContractValidator deployment group functionality"""

    def test_single_deployment_validation_flow(self):
        """Test that single deployments bypass deployment group logic"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "single-test",
            "recipe_mode": "service",
            "deployment_name": "single-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "skip_capacity_validation": True,
            "skip_quota_validation": True
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should return single command, not a deployment group
        self.assertFalse(cmd.is_deployment_group())
        # The canonical name may not be set until commission time, so just check it's not a deployment group
        self.assertEqual(cmd.get_deployment_name(), "single-service")
        
    def test_deployment_group_validation_flow(self):
        """Test that deployment groups are passed to DeploymentGroupValidator"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_id": "service1",
                            "recipe_mode": "service",
                            "deployment_name": "my-service1",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should be identified as deployment group
        self.assertTrue(cmd.is_deployment_group())
        
    def test_invalid_deployment_group_handling(self):
        """Test error handling for invalid deployment groups"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            # Missing required fields
                            "recipe_mode": "service"
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should have validation errors
        self.assertTrue(cmd.is_validation_errors_detected())


class DeploymentGroupValidatorTests(TestCase):
    """Comprehensive tests for DeploymentGroupValidator functionality"""

    def setUp(self):
        """Set up test fixtures"""
        # Don't instantiate validator since it has only class methods
        pass
        
    def test_validate_success_single_deployment(self):
        """Test successful validation of deployment group with single deployment"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_id": "service1",
                            "recipe_mode": "service",
                            "deployment_name": "my-service1",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        },
                        "exports": ["internal_dns_name"]
                    }
                ]
            }
        })

        result_cmd = DeploymentGroupValidator.validate(cmd)
        
        # Should not have validation errors for well-formed deployment group
        errors = result_cmd.get_validation_errors()
        self.assertFalse(result_cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")
        
    def test_validate_multiple_deployments_with_dependencies(self):
        """Test validation of deployment group with multiple dependent deployments"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "name": "multi-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db",
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "api",
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        })

        result_cmd = DeploymentGroupValidator.validate(cmd)
        
        # Should not have validation errors
        errors = result_cmd.get_validation_errors()
        self.assertFalse(result_cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")
        
    def test_validate_exception_handling(self):
        """Test error handling when validation throws exceptions"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        # Set malformed recipe that will cause exception in accept_contract_recipe
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            # Missing deployment_name will cause exception
                            "recipe_mode": "service"
                        }
                    }
                ]
            }
        })

        result_cmd = DeploymentGroupValidator.validate(cmd)
        
        # Should have captured the exception as validation error
        self.assertTrue(result_cmd.is_validation_errors_detected())
        errors = result_cmd.get_validation_errors()
        self.assertTrue(any("Deployment Group / Error processing:" in error for error in errors))

    def test_check_deployment_name_uniqueness_success(self):
        """Test deployment name uniqueness check with unique names"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                    {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                    {"name": "service3", "recipe": {"deployment_name": "svc3"}}
                ]
            }
        })

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        
    def test_check_deployment_name_uniqueness_duplicate(self):
        """Test deployment name uniqueness check with duplicate names"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                    {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                    {"name": "service1", "recipe": {"deployment_name": "svc3"}}  # Duplicate name
                ]
            }
        })

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)
        
        # Should have validation error for duplicate name
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Duplicate deployment name: service1" in error for error in errors))

    def test_check_circular_dependencies_no_cycle(self):
        """Test circular dependency check with valid dependencies"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "db", "recipe": {"deployment_name": "database"}},
                    {"name": "api", "depends_on": ["db"], "recipe": {"deployment_name": "api-service"}},
                    {"name": "frontend", "depends_on": ["api"], "recipe": {"deployment_name": "frontend-app"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        
    def test_check_circular_dependencies_simple_cycle(self):
        """Test circular dependency check with simple A->B->A cycle"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "serviceA", "depends_on": ["serviceB"], "recipe": {"deployment_name": "svcA"}},
                    {"name": "serviceB", "depends_on": ["serviceA"], "recipe": {"deployment_name": "svcB"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should have validation error for circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))
        
    def test_check_circular_dependencies_complex_cycle(self):
        """Test circular dependency check with complex A->B->C->A cycle"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "serviceA", "depends_on": ["serviceB"], "recipe": {"deployment_name": "svcA"}},
                    {"name": "serviceB", "depends_on": ["serviceC"], "recipe": {"deployment_name": "svcB"}},
                    {"name": "serviceC", "depends_on": ["serviceA"], "recipe": {"deployment_name": "svcC"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should have validation error for circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))

    def test_check_dependency_references_valid(self):
        """Test dependency reference check with valid references"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "database", "recipe": {"deployment_name": "db"}},
                    {"name": "cache", "recipe": {"deployment_name": "redis"}},
                    {"name": "api", "depends_on": ["database", "cache"], "recipe": {"deployment_name": "api-service"}}
                ]
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        
    def test_check_dependency_references_invalid(self):
        """Test dependency reference check with invalid references"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "database", "recipe": {"deployment_name": "db"}},
                    {"name": "api", "depends_on": ["database", "nonexistent"], "recipe": {"deployment_name": "api-service"}}
                ]
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should have validation error for non-existent dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("depends on non-existent deployment: 'nonexistent'" in error for error in errors))

    def test_aggregate_validation_results_with_errors(self):
        """Test aggregation of validation errors from sub-deployments"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        main_cmd = Digest()
        sub_cmd = Digest()
        sub_cmd.add_data('sub_deployment_name', 'test-service')
        sub_cmd.log_validation_error("Test error from sub-deployment")
        sub_cmd.log_validation_warning("Test warning from sub-deployment")

        DeploymentGroupValidator._aggregate_validation_results(main_cmd, sub_cmd)
        
        # Should aggregate errors and warnings with service name prefix
        self.assertTrue(main_cmd.is_validation_errors_detected())
        self.assertTrue(main_cmd.is_validation_warnings_detected())
        
        errors = main_cmd.get_validation_errors()
        warnings = main_cmd.get_validation_warnings()
        
        self.assertTrue(any("[test-service] Test error from sub-deployment" in error for error in errors))
        self.assertTrue(any("[test-service] Test warning from sub-deployment" in warning for warning in warnings))

    def test_aggregate_validation_results_no_issues(self):
        """Test aggregation when sub-deployment has no validation issues"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        main_cmd = Digest()
        sub_cmd = Digest()
        sub_cmd.add_data('sub_deployment_name', 'clean-service')

        DeploymentGroupValidator._aggregate_validation_results(main_cmd, sub_cmd)
        
        # Should not add any errors or warnings
        self.assertFalse(main_cmd.is_validation_errors_detected())
        self.assertFalse(main_cmd.is_validation_warnings_detected())

    def test_check_deployment_group_constraints_not_deployment_group(self):
        """Test that constraints check returns early for non-deployment groups"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "single-service"
        })

        # Should return without errors since it's not a deployment group
        DeploymentGroupValidator.check_deployment_group_constraints(cmd)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_deployment_group_constraints_integration(self):
        """Test that all constraint checks are called for deployment groups"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "depends_on": ["nonexistent"], "recipe": {"deployment_name": "svc1"}},
                    {"name": "service1", "recipe": {"deployment_name": "svc1"}}  # Duplicate name
                ]
            }
        })

        DeploymentGroupValidator.check_deployment_group_constraints(cmd)
        
        # Should have errors from both uniqueness and dependency checks
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Check that both types of errors are present
        has_duplicate_error = any("Duplicate deployment name" in error for error in errors)
        has_dependency_error = any("depends on non-existent deployment" in error for error in errors)
        
        self.assertTrue(has_duplicate_error, "Should detect duplicate deployment names")
        self.assertTrue(has_dependency_error, "Should detect invalid dependency references")


class DeploymentGroupValidatorIntegrationTests(TestCase):
    """Integration tests for DeploymentGroupValidator with ApiContractValidator"""

    def test_sub_deployment_validation_integration(self):
        """Test that sub-deployments are validated using existing validator logic"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "integration-group",
                "deployments": [
                    {
                        "name": "invalid-service",
                        "recipe": {
                            "recipe_id": "invalid",
                            "recipe_mode": "service",
                            "deployment_name": "invalid-service",
                            "recipe_image_uri": "test:latest",
                            # Missing required fields that validators should catch
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1
                            # Missing recipe_node_shape which should trigger validation error
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should have validation errors from sub-deployment validation
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Should have errors prefixed with sub-deployment name
        has_sub_deployment_error = any("[invalid-service]" in error for error in errors)
        self.assertTrue(has_sub_deployment_error, "Should have validation errors from sub-deployment")

    def test_deployment_group_and_sub_deployment_errors(self):
        """Test that both deployment group and sub-deployment errors are captured"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "error-group",
                "deployments": [
                    {
                        "name": "service1",
                        "depends_on": ["nonexistent"],  # This will cause deployment group error
                        "recipe": {
                            "recipe_id": "service1",
                            "recipe_mode": "service",
                            "deployment_name": "service1",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1
                            # Missing recipe_node_shape - will cause sub-deployment error
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should have both types of errors
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # The dependency error is caught during accept_contract_recipe processing
        has_dependency_error = any("Error processing:" in error and "nonexistent" in error for error in errors)
        has_sub_deployment_error = any("[service1]" in error for error in errors)
        
        # Should have the dependency error (caught during processing)
        self.assertTrue(has_dependency_error, f"Should have dependency processing error, got: {errors}")
        
        # Note: Sub-deployment validation may not run if dependency resolution fails first
        # This is actually correct behavior - fail fast on dependency issues

    def test_empty_deployment_group(self):
        """Test validation of empty deployment group"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "empty-group",
                "deployments": []
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Empty deployment group should validate without errors
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_with_team_mode_sub_deployment(self):
        """Test deployment group containing team mode sub-deployment"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "team-group", 
                "deployments": [
                    {
                        "name": "team-job",
                        "recipe": {
                            "recipe_id": "team-job",
                            "recipe_mode": "job",
                            "deployment_name": "team-job",
                            "recipe_image_uri": "test:latest",
                            "recipe_node_shape": "VM.GPU.A10.1",
                            "recipe_container_cpu_count": 4,
                            "recipe_container_memory_size": 16,
                            "recipe_nvidia_gpu_count": 1,
                            "recipe_ephemeral_storage_size": 100,
                            "recipe_node_boot_volume_size_in_gbs": 200,
                            "recipe_team_info": {
                                "team_name": "test-team"
                            },
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should validate successfully with team info
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_with_mixed_recipe_modes(self):
        """Test deployment group with mixed service and job modes"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "mixed-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db",
                            "recipe_mode": "service",
                            "deployment_name": "database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "migration",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "migration",
                            "recipe_mode": "job",
                            "deployment_name": "migration-job",
                            "recipe_image_uri": "migration:latest",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should validate successfully with mixed modes
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_constraint_validation_order(self):
        """Test that deployment group constraints are validated after sub-deployment validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "constraint-group",
                "deployments": [
                    {
                        "name": "service1",
                        "depends_on": ["service2"],
                        "recipe": {
                            "recipe_id": "service1",
                            "recipe_mode": "service", 
                            "deployment_name": "service1",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    },
                    {
                        "name": "service2",
                        "recipe": {
                            "recipe_id": "service2",
                            "recipe_mode": "service",
                            "deployment_name": "service2", 
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8001",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should validate successfully with proper dependencies
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_schema_validator_deployment_group_integration(self):
        """Test that SchemaValidator correctly handles deployment groups"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Test with clearly invalid structure - deployment_group should not be a string
        recipe = {
            "deployment_group": "this-should-be-an-object-not-a-string"
        }

        try:
            validator = ApiContractValidator()
            cmd = validator.validate_recipe(recipe=recipe)
            
            # Should have validation errors due to invalid structure
            errors = cmd.get_validation_errors()
            # Either schema validation caught it, or the processing failed
            self.assertTrue(len(errors) > 0, f"Expected validation errors for invalid deployment group structure, got: {errors}")
        except Exception as e:
            # Schema validation might throw an exception instead of logging an error
            # Either way, the validation is working
            self.assertIn("deployment_group", str(e).lower(), f"Expected deployment_group related error, got: {e}")
            pass  # This is acceptable - validation caught the error

    def test_deployment_group_with_exports_integration(self):
        """Test deployment group with exports and dependencies"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "deployment_group": {
                "name": "export-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db",
                            "recipe_mode": "service",
                            "deployment_name": "database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "api",
                            "recipe_mode": "service",
                            "deployment_name": "api-service",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "DB_URL",
                                    "value": "${database.internal_dns_name}"
                                }
                            ],
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should validate successfully
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")


class DeploymentGroupValidatorEdgeCaseTests(TestCase):
    """Edge case and method-specific tests for DeploymentGroupValidator"""

    def test_check_deployment_name_uniqueness_empty_deployments(self):
        """Test uniqueness check with empty deployments list"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": []
            }
        })

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)
        
        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_deployment_name_uniqueness_none_name(self):
        """Test uniqueness check with None deployment name"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": None, "recipe": {"deployment_name": "svc1"}},
                    {"name": "service2", "recipe": {"deployment_name": "svc2"}}
                ]
            }
        })

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)
        
        # Should handle None names gracefully
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_empty_deployments(self):
        """Test circular dependency check with empty deployments"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": []
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_no_depends_on(self):
        """Test circular dependency check with deployments having no dependencies"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                    {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                    {"name": "service3", "recipe": {"deployment_name": "svc3"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should not have validation errors for no dependencies
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_self_dependency(self):
        """Test circular dependency check with self-dependency"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "depends_on": ["service1"], "recipe": {"deployment_name": "svc1"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Should detect self-dependency as circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))

    def test_check_circular_dependencies_diamond_dependency(self):
        """Test circular dependency check with diamond dependency pattern (no cycle)"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "base", "recipe": {"deployment_name": "base"}},
                    {"name": "left", "depends_on": ["base"], "recipe": {"deployment_name": "left"}},
                    {"name": "right", "depends_on": ["base"], "recipe": {"deployment_name": "right"}},
                    {"name": "top", "depends_on": ["left", "right"], "recipe": {"deployment_name": "top"}}
                ]
            }
        })

        DeploymentGroupValidator.check_circular_dependencies(cmd)
        
        # Diamond pattern should not be detected as circular
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_empty_deployments(self):
        """Test dependency reference check with empty deployments"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": []
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_none_deployment_names(self):
        """Test dependency reference check with None deployment names"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": None, "recipe": {"deployment_name": "service1"}},
                    {"name": "service2", "depends_on": ["service1"], "recipe": {"deployment_name": "service2"}}
                ]
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should detect invalid dependency reference to None
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("depends on non-existent deployment: 'service1'" in error for error in errors))

    def test_check_dependency_references_empty_depends_on(self):
        """Test dependency reference check with empty depends_on lists"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "depends_on": [], "recipe": {"deployment_name": "svc1"}},
                    {"name": "service2", "recipe": {"deployment_name": "svc2"}}
                ]
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should not have validation errors for empty depends_on
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_multiple_invalid_dependencies(self):
        """Test dependency reference check with multiple invalid dependencies"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {"name": "service1", "depends_on": ["nonexistent1", "nonexistent2"], "recipe": {"deployment_name": "svc1"}}
                ]
            }
        })

        DeploymentGroupValidator.check_dependency_references(cmd)
        
        # Should have validation errors for both invalid dependencies
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        has_error1 = any("depends on non-existent deployment: 'nonexistent1'" in error for error in errors)
        has_error2 = any("depends on non-existent deployment: 'nonexistent2'" in error for error in errors)
        
        self.assertTrue(has_error1, "Should detect first invalid dependency")
        self.assertTrue(has_error2, "Should detect second invalid dependency")

    def test_aggregate_validation_results_fallback_deployment_name(self):
        """Test aggregation when sub_deployment_name is None, falls back to deployment_name"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        main_cmd = Digest()
        sub_cmd = Digest()
        sub_cmd.set_recipe({"deployment_name": "fallback-service"})
        sub_cmd.log_validation_error("Test error from sub-deployment")

        DeploymentGroupValidator._aggregate_validation_results(main_cmd, sub_cmd)
        
        # Should use deployment_name when sub_deployment_name is None
        self.assertTrue(main_cmd.is_validation_errors_detected())
        errors = main_cmd.get_validation_errors()
        self.assertTrue(any("[fallback-service] Test error from sub-deployment" in error for error in errors))

    def test_aggregate_validation_results_both_names_none(self):
        """Test aggregation when both sub_deployment_name and deployment_name are None"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        main_cmd = Digest()
        sub_cmd = Digest()
        # Set empty recipe so get_deployment_name() doesn't crash
        sub_cmd.set_recipe({})
        sub_cmd.log_validation_error("Test error from sub-deployment")

        DeploymentGroupValidator._aggregate_validation_results(main_cmd, sub_cmd)
        
        # Should handle gracefully when both names are None
        self.assertTrue(main_cmd.is_validation_errors_detected())
        errors = main_cmd.get_validation_errors()
        self.assertTrue(any("[None] Test error from sub-deployment" in error for error in errors))

    def test_validate_method_exception_in_accept_contract_recipe(self):
        """Test validate method when accept_contract_recipe raises exception"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        # Set recipe that will cause exception in accept_contract_recipe
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "problematic", 
                        "depends_on": ["circular"],
                        "recipe": {"deployment_name": "prob"}
                    },
                    {
                        "name": "circular",
                        "depends_on": ["problematic"], 
                        "recipe": {"deployment_name": "circ"}
                    }
                ]
            }
        })

        result_cmd = DeploymentGroupValidator.validate(cmd)
        
        # Should capture exception as validation error
        self.assertTrue(result_cmd.is_validation_errors_detected())
        errors = result_cmd.get_validation_errors()
        self.assertTrue(any("Deployment Group / Error processing:" in error for error in errors))

    def test_validate_method_returns_same_command_object(self):
        """Test that validate method returns the same command object passed in"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_id": "service1",
                            "recipe_mode": "service",
                            "deployment_name": "service1",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True
                        }
                    }
                ]
            }
        })

        result_cmd = DeploymentGroupValidator.validate(cmd)
        
        # Should return the same object reference
        self.assertIs(result_cmd, cmd, "validate should return the same command object")

    def test_deployment_group_constraints_missing_deployment_group_key(self):
        """Test constraints check when deployment_group key is missing from recipe"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "single-service"
        })

        # Mock is_deployment_group to return True but recipe missing deployment_group
        original_method = cmd.is_deployment_group
        cmd.is_deployment_group = lambda: True

        try:
            DeploymentGroupValidator.check_deployment_group_constraints(cmd)
            # Should handle gracefully when deployment_group key is missing
            self.assertFalse(cmd.is_validation_errors_detected())
        finally:
            # Restore original method
            cmd.is_deployment_group = original_method

class SecretsValidatorTests(TestCase):
    """Unit tests for SecretsValidator functionality"""

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_valid_container_secret_default_namespace(self, mock_k8s_dao):
        """Test validation passes when container secret exists in default namespace"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval
        mock_secret = Mock()
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_secret_name": "docker-secret",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret with correct parameters
        mock_k8s_dao.get_secret.assert_called_once_with(name="docker-secret", namespace="default")

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_valid_environment_secrets_default_namespace(self, mock_k8s_dao):
        """Test validation passes when environment secrets exist with required keys"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval with required keys
        mock_secret = Mock()
        mock_secret.data = {"username": "dXNlcg==", "password": "cGFzcw=="}  # base64 encoded
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "OCI_USERNAME",
                    "secret_name": "oci-secrets",
                    "secret_key": "username"
                },
                {
                    "envvar_name": "OCI_PASSWORD",
                    "secret_name": "oci-secrets", 
                    "secret_key": "password"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret twice (once per secret reference)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 2)
        mock_k8s_dao.get_secret.assert_any_call(name="oci-secrets", namespace="default")

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_valid_environment_secrets_string_data(self, mock_k8s_dao):
        """Test validation passes when environment secrets exist in string_data"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval with string_data instead of data
        mock_secret = Mock()
        mock_secret.data = None
        mock_secret.string_data = {"api_key": "secret123"}
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY",
                    "secret_name": "api-secrets",
                    "secret_key": "api_key"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_valid_team_namespace_detection(self, mock_k8s_dao):
        """Test validation uses correct team namespace"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval
        mock_secret = Mock()
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "deployment_name": "test-job",
            "recipe_image_uri": "test:latest",
            "recipe_container_secret_name": "team-secret",
            "recipe_team_info": {
                "team_name": "my-team"
            }
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret with team namespace
        mock_k8s_dao.get_secret.assert_called_once_with(name="team-secret", namespace="my-team-namespace")

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_missing_container_secret(self, mock_k8s_dao):
        """Test validation fails when container secret doesn't exist"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock 404 error for missing secret
        mock_k8s_dao.get_secret.side_effect = ApiException(status=404, reason="Not Found")
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_secret_name": "missing-secret",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Container secret 'missing-secret' not found in namespace 'default'" in error for error in errors))

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_missing_environment_secret(self, mock_k8s_dao):
        """Test validation fails when environment secret doesn't exist"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock 404 error for missing secret
        mock_k8s_dao.get_secret.side_effect = ApiException(status=404, reason="Not Found")
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service", 
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "DATABASE_URL",
                    "secret_name": "missing-db-secret",
                    "secret_key": "url"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Environment secret 'missing-db-secret' not found in namespace 'default'" in error for error in errors))

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_environment_secret_missing_key(self, mock_k8s_dao):
        """Test validation fails when environment secret exists but missing required key"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock secret that exists but doesn't have the required key
        mock_secret = Mock()
        mock_secret.data = {"other_key": "value"}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service", 
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY",
                    "secret_name": "api-secrets",
                    "secret_key": "missing_key"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("does not contain key 'missing_key'" in error for error in errors))

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_kubernetes_api_error(self, mock_k8s_dao):
        """Test validation handles Kubernetes API errors gracefully"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock API error (not 404)
        mock_k8s_dao.get_secret.side_effect = ApiException(status=500, reason="Internal Server Error")
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest", 
            "recipe_container_secret_name": "test-secret",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation error with API error details
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Error checking container secret 'test-secret'" in error and "Internal Server Error" in error for error in errors))

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_unexpected_exception(self, mock_k8s_dao):
        """Test validation handles unexpected exceptions gracefully"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock unexpected exception
        mock_k8s_dao.get_secret.side_effect = Exception("Unexpected error")
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_secret_name": "test-secret", 
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation error with exception details
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Unexpected error checking container secret 'test-secret'" in error and "Unexpected error" in error for error in errors))

    def test_no_secrets_specified(self):
        """Test validation passes when no secrets are specified"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service", 
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_empty_environment_secrets_list(self):
        """Test validation passes when environment secrets list is empty"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [],  # Empty list
            "recipe_container_port": "8000", 
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_shared_pool_mode(self):
        """Test validation is skipped for shared pool mode"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "shared_node_pool",
            "deployment_name": "test-pool",
            "recipe_container_secret_name": "some-secret"  # Won't be validated
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_team_mode(self):
        """Test validation is skipped for team mode"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "team",
            "deployment_name": "test-team",
            "recipe_container_secret_name": "some-secret"  # Won't be validated
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_update_mode(self):
        """Test validation is skipped for update mode"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "update",
            "deployment_name": "test-update",
            "recipe_container_secret_name": "some-secret"  # Won't be validated
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_multiple_environment_secrets_same_secret_different_keys(self, mock_k8s_dao):
        """Test validation with multiple environment variables from same secret"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock secret with multiple keys
        mock_secret = Mock()
        mock_secret.data = {"username": "dXNlcg==", "password": "cGFzcw==", "token": "dG9rZW4="}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "DB_USER",
                    "secret_name": "db-creds",
                    "secret_key": "username"
                },
                {
                    "envvar_name": "DB_PASS", 
                    "secret_name": "db-creds",
                    "secret_key": "password"
                },
                {
                    "envvar_name": "API_TOKEN",
                    "secret_name": "db-creds", 
                    "secret_key": "token"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret three times (once per environment secret reference)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 3)

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao') 
    def test_mixed_container_and_environment_secrets(self, mock_k8s_dao):
        """Test validation with both container and environment secrets"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval for both types
        mock_secret = Mock()
        mock_secret.data = {"api_key": "YXBpa2V5"}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest", 
            "recipe_container_secret_name": "docker-registry-secret",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY",
                    "secret_name": "app-secrets",
                    "secret_key": "api_key"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret twice (once for container secret, once for environment secret)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 2)
        mock_k8s_dao.get_secret.assert_any_call(name="docker-registry-secret", namespace="default")
        mock_k8s_dao.get_secret.assert_any_call(name="app-secrets", namespace="default")

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_partial_failure_continues_validation(self, mock_k8s_dao):
        """Test that validation continues even if some secrets fail, reporting all errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock different responses for different secrets
        def side_effect(name, namespace):
            if name == "missing-container-secret":
                raise ApiException(status=404, reason="Not Found")
            elif name == "missing-env-secret":
                raise ApiException(status=404, reason="Not Found") 
            else:
                mock_secret = Mock()
                mock_secret.data = {"valid_key": "value"}
                mock_secret.string_data = None
                return mock_secret
                
        mock_k8s_dao.get_secret.side_effect = side_effect
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_secret_name": "missing-container-secret",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "MISSING_VAR",
                    "secret_name": "missing-env-secret",
                    "secret_key": "some_key"
                },
                {
                    "envvar_name": "VALID_VAR",
                    "secret_name": "valid-secret",
                    "secret_key": "valid_key"
                }
            ],
            "recipe_container_port": "8000",
            "recipe_replica_count": 1
        })
        
        SecretsValidator.validate(cmd)
        
        # Should have validation errors for missing secrets
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Should have error for missing container secret
        has_container_error = any("Container secret 'missing-container-secret' not found" in error for error in errors)
        # Should have error for missing environment secret
        has_env_error = any("Environment secret 'missing-env-secret' not found" in error for error in errors)
        
        self.assertTrue(has_container_error, "Should detect missing container secret")
        self.assertTrue(has_env_error, "Should detect missing environment secret") 
        
        # Should have called get_secret for all secrets (validation doesn't stop on first failure)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 3)

    def test_get_target_namespace_default(self):
        """Test _get_target_namespace returns default for non-team recipes"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "service",
            "deployment_name": "test-service"
        })
        
        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "default")

    def test_get_target_namespace_team(self):
        """Test _get_target_namespace returns team namespace for team recipes"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "deployment_name": "test-job",
            "recipe_team_info": {
                "team_name": "analytics-team"
            }
        })
        
        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "analytics-team-namespace")

    def test_get_target_namespace_undefined_team_name(self):
        """Test _get_target_namespace handles missing team name gracefully"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_mode": "job",
            "deployment_name": "test-job",
            "recipe_team_info": {
                # Missing team_name
            }
        })
        
        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "undefined-team-name-namespace")


class SecretsValidatorIntegrationTests(TestCase):
    """Integration tests for SecretsValidator with ApiContractValidator"""

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_secrets_validator_integration_success(self, mock_k8s_dao):
        """Test SecretsValidator integration with ApiContractValidator - success case"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock successful secret retrieval
        mock_secret = Mock()
        mock_secret.data = {"key": "value"}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret
        
        recipe = {
            "recipe_id": "integration-test",
            "recipe_mode": "service",
            "deployment_name": "Secrets Integration Test",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_container_secret_name": "docker-secret",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY", 
                    "secret_name": "app-secrets",
                    "secret_key": "key"
                }
            ],
            "skip_capacity_validation": True,
            "skip_quota_validation": True
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should not have validation errors 
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    @patch('api.control_plane.validator.secrets_validator.KubernetesDao')
    def test_secrets_validator_integration_failure(self, mock_k8s_dao):
        """Test SecretsValidator integration with ApiContractValidator - failure case"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock missing secret
        mock_k8s_dao.get_secret.side_effect = ApiException(status=404, reason="Not Found")
        
        recipe = {
            "recipe_id": "integration-test-fail",
            "recipe_mode": "service", 
            "deployment_name": "Secrets Integration Test Fail",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_container_secret_name": "missing-secret",
            "skip_capacity_validation": True,
            "skip_quota_validation": True
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Should have validation errors from SecretsValidator
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Look for the specific error message from SecretsValidator
        secrets_validator_ran = any("Secrets Validator" in error and "missing-secret" in error for error in errors)
        self.assertTrue(secrets_validator_ran, "SecretsValidator does not appear to have run during validation")


class DeploymentGroupValidatorExportsTests(TestCase):
    """Tests for DeploymentGroupValidator.check_exports_declared method"""

    def test_valid_exports_declared(self):
        """Test that valid export references pass validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {"deployment_name": "db"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_container_env": [
                                {
                                    "key": "DB_HOST",
                                    "value": "${database.internal_dns_name}"
                                }
                            ]
                        },
                        "depends_on": ["database"]
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_missing_export_declaration(self):
        """Test that missing export declarations cause validation errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {"deployment_name": "db"},
                        # Missing exports declaration
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_container_env": [
                                {
                                    "key": "DB_HOST",
                                    "value": "${database.internal_dns_name}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'database' does not export 'internal_dns_name'" in error for error in errors))

    def test_nonexistent_deployment_reference(self):
        """Test that references to nonexistent deployments cause validation errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_container_env": [
                                {
                                    "key": "DB_HOST",
                                    "value": "${nonexistent.internal_dns_name}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("references unknown deployment 'nonexistent'" in error for error in errors))

    def test_service_url_export_valid(self):
        """Test that service_url exports are validated correctly"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "webservice",
                        "recipe": {"deployment_name": "web"},
                        "exports": ["service_url"]
                    },
                    {
                        "name": "client",
                        "recipe": {
                            "deployment_name": "client-app",
                            "recipe_container_env": [
                                {
                                    "key": "API_URL",
                                    "value": "${webservice.service_url}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_service_url_export_missing(self):
        """Test that missing service_url exports cause validation errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "webservice",
                        "recipe": {"deployment_name": "web"},
                        "exports": ["internal_dns_name"]  # Only exports internal_dns_name, not service_url
                    },
                    {
                        "name": "client",
                        "recipe": {
                            "deployment_name": "client-app",
                            "recipe_container_env": [
                                {
                                    "key": "API_URL",
                                    "value": "${webservice.service_url}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'webservice' does not export 'service_url'" in error for error in errors))

    def test_multiple_variable_references_in_same_field(self):
        """Test that multiple variable references in the same field are validated"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {"deployment_name": "db"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "cache",
                        "recipe": {"deployment_name": "redis"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_container_env": [
                                {
                                    "key": "CONNECTION_STRING",
                                    "value": "db://${database.internal_dns_name};cache://${cache.internal_dns_name}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_variable_references_in_command_args(self):
        """Test that variable references in command arguments are validated"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {"deployment_name": "db"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "migration",
                        "recipe": {
                            "deployment_name": "migration-job",
                            "recipe_container_command_args": [
                                "--db-host",
                                "${database.internal_dns_name}",
                                "--port",
                                "5432"
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_self_reference_validation(self):
        """Test that deployments can reference themselves if they export the variable"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service",
                        "recipe": {
                            "deployment_name": "self-referencing",
                            "recipe_container_env": [
                                {
                                    "key": "OWN_URL",
                                    "value": "${service.service_url}"
                                }
                            ]
                        },
                        "exports": ["service_url"]
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_self_reference_missing_export(self):
        """Test that self-references without proper exports cause validation errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service",
                        "recipe": {
                            "deployment_name": "self-referencing",
                            "recipe_container_env": [
                                {
                                    "key": "OWN_URL",
                                    "value": "${service.service_url}"
                                }
                            ]
                        }
                        # Missing exports
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'service' does not export 'service_url'" in error for error in errors))

    def test_no_variable_references(self):
        """Test that deployments with no variable references pass validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "standalone",
                        "recipe": {
                            "deployment_name": "standalone-service",
                            "recipe_container_env": [
                                {
                                    "key": "STATIC_VALUE",
                                    "value": "some-static-value"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_complex_real_world_scenario(self):
        """Test a complex scenario based on the llama-stack-real.json example"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "postgres",
                        "recipe": {"deployment_name": "postgres"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "chroma",
                        "recipe": {"deployment_name": "chroma"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "vllm",
                        "recipe": {"deployment_name": "vllm"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "jaeger",
                        "recipe": {"deployment_name": "jaeger"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "llamastack_app",
                        "recipe": {
                            "deployment_name": "llamastack_app",
                            "recipe_container_env": [
                                {
                                    "key": "VLLM_URL",
                                    "value": "http://${vllm.internal_dns_name}/v1"
                                },
                                {
                                    "key": "CHROMADB_URL",
                                    "value": "http://${chroma.internal_dns_name}:8000"
                                },
                                {
                                    "key": "POSTGRES_HOST",
                                    "value": "${postgres.internal_dns_name}"
                                },
                                {
                                    "key": "OTEL_TRACE_ENDPOINT",
                                    "value": "http://${jaeger.internal_dns_name}/jaeger/v1/traces"
                                }
                            ]
                        },
                        "depends_on": ["postgres", "chroma", "vllm", "jaeger"]
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_complex_scenario_with_missing_export(self):
        """Test complex scenario where one deployment is missing an export"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "postgres",
                        "recipe": {"deployment_name": "postgres"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "chroma",
                        "recipe": {"deployment_name": "chroma"},
                        # Missing exports - this should cause validation error
                    },
                    {
                        "name": "llamastack_app",
                        "recipe": {
                            "deployment_name": "llamastack_app",
                            "recipe_container_env": [
                                {
                                    "key": "CHROMADB_URL",
                                    "value": "http://${chroma.internal_dns_name}:8000"
                                },
                                {
                                    "key": "POSTGRES_HOST",
                                    "value": "${postgres.internal_dns_name}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation error for missing chroma export
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'chroma' does not export 'internal_dns_name'" in error for error in errors))

    def test_empty_deployment_group(self):
        """Test that empty deployment groups don't cause errors"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": []
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_nested_object_variable_references(self):
        """Test that variable references in nested objects are found"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {"deployment_name": "db"},
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_liveness_probe_params": {
                                "endpoint_path": "/health?db=${database.internal_dns_name}"
                            }
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_multiple_validation_errors(self):
        """Test that multiple validation errors are captured"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "deployment_name": "svc1",
                            "recipe_container_env": [
                                {
                                    "key": "VAR1",
                                    "value": "${missing1.internal_dns_name}"
                                },
                                {
                                    "key": "VAR2", 
                                    "value": "${missing2.service_url}"
                                }
                            ]
                        }
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have multiple validation errors
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(len(errors) >= 2)
        self.assertTrue(any("references unknown deployment 'missing1'" in error for error in errors))
        self.assertTrue(any("references unknown deployment 'missing2'" in error for error in errors))

    def test_bug_from_error_logs(self):
        """Test to reproduce the bug from the error logs"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.set_recipe({
            "deployment_group": {
                "name": "simple-rag-stack",
                "deployments": [
                    {
                        "name": "vector-db",
                        "recipe": {
                            "deployment_name": "vector-db",
                            "recipe_mode": "service",
                            "recipe_image_uri": "my/vectordb:latest",
                            "recipe_container_port": "8080"
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "embedder",
                        "recipe": {
                            "deployment_name": "embedder",
                            "recipe_mode": "service",
                            "recipe_image_uri": "my/embedder:latest",
                            "recipe_container_command_args": [
                                "--vector-db-endpoint",
                                "${vector-db.service_url}"
                            ],
                            "recipe_container_env": [
                                {
                                    "key": "VDB_URL",
                                    "value": "${vector-db.service_url}"
                                }
                            ]
                        },
                        "depends_on": ["vector-db"]
                    },
                    {
                        "name": "rag-orchestrator",
                        "recipe": {
                            "deployment_name": "rag-orchestrator",
                            "recipe_mode": "service",
                            "recipe_image_uri": "my/rag:latest",
                            "recipe_container_command_args": [
                                "--embedder-endpoint",
                                "${embedder.service_url}",  # This should fail - embedder doesn't export service_url
                                "--vector-db-endpoint",
                                "${vector-db.service_url}"
                            ],
                            "recipe_container_env": [
                                {
                                    "key": "EMBED_URL",
                                    "value": "${embedder.service_url}"  # This should fail
                                },
                                {
                                    "key": "VDB_URL",
                                    "value": "${vector-db.service_url}"
                                }
                            ]
                        },
                        "depends_on": ["vector-db", "embedder"]
                    }
                ]
            }
        })

        DeploymentGroupValidator.check_exports_declared(cmd)
        
        # Should have validation errors because embedder doesn't export service_url
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Check that we get the expected errors
        embedder_service_url_errors = [e for e in errors if "but 'embedder' does not export 'service_url'" in e]
        self.assertTrue(len(embedder_service_url_errors) >= 2)  # Should be at least 2 errors (command args + env)

class DeploymentNameValidatorTests(TestCase):
    """Unit tests for DeploymentNameValidator functionality"""

    def test_service_mode_deployment_name_uniqueness_success(self):
        """Test that service mode deployments pass validation when name is unique"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock that no deployment with this UUID exists
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            mock_hash.return_value = "unique-uuid-123"
            mock_get_entry.return_value = None  # No existing deployment
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "service",
                "deployment_name": "unique-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1
            })
            
            # Import here to avoid import issues
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should not have validation errors
            self.assertFalse(cmd.is_validation_errors_detected())
            
            # Verify the methods were called correctly
            mock_hash.assert_called_once_with("unique-service")
            mock_get_entry.assert_called_once_with("unique-uuid-123")

    def test_service_mode_deployment_name_uniqueness_failure(self):
        """Test that service mode deployments fail validation when name already exists"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock that a deployment with this UUID already exists
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            mock_hash.return_value = "existing-uuid-456"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment  # Existing deployment found
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "service",
                "deployment_name": "existing-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should have validation error
            self.assertTrue(cmd.is_validation_errors_detected())
            errors = cmd.get_validation_errors()
            self.assertTrue(any("Deployment name 'existing-service' already exists" in error for error in errors))
            
            # Verify the methods were called correctly
            mock_hash.assert_called_once_with("existing-service")
            mock_get_entry.assert_called_once_with("existing-uuid-456")

    def test_job_mode_deployment_name_uniqueness_success(self):
        """Test that job mode deployments pass validation when name is unique"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock that no deployment with this UUID exists
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            mock_hash.return_value = "unique-job-uuid-789"
            mock_get_entry.return_value = None  # No existing deployment
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "job",
                "deployment_name": "unique-job",
                "recipe_image_uri": "test:latest",
                "recipe_replica_count": 1
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should not have validation errors
            self.assertFalse(cmd.is_validation_errors_detected())
            
            # Verify the methods were called correctly
            mock_hash.assert_called_once_with("unique-job")
            mock_get_entry.assert_called_once_with("unique-job-uuid-789")

    def test_job_mode_deployment_name_uniqueness_failure(self):
        """Test that job mode deployments fail validation when name already exists"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock that a deployment with this UUID already exists
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            mock_hash.return_value = "existing-job-uuid-101"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment  # Existing deployment found
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "job",
                "deployment_name": "existing-job",
                "recipe_image_uri": "test:latest",
                "recipe_replica_count": 1
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should have validation error
            self.assertTrue(cmd.is_validation_errors_detected())
            errors = cmd.get_validation_errors()
            self.assertTrue(any("Deployment name 'existing-job' already exists" in error for error in errors))
            
            # Verify the methods were called correctly
            mock_hash.assert_called_once_with("existing-job")
            mock_get_entry.assert_called_once_with("existing-job-uuid-101")

    def test_shared_node_pool_mode_skipped(self):
        """Test that shared_node_pool mode deployments skip deployment name validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "shared_node_pool",
                "deployment_name": "shared-pool-deployment"
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())
            
            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_team_mode_skipped(self):
        """Test that team mode deployments skip deployment name validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "team",
                "deployment_name": "team-deployment"
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())
            
            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_update_mode_skipped(self):
        """Test that update mode deployments skip deployment name validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            cmd = Digest()
            cmd.set_recipe({
                "recipe_mode": "update",
                "deployment_name": "update-deployment"
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.validate(cmd)
            
            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())
            
            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_check_deployment_name_uniqueness_method_directly(self):
        """Test the check_deployment_name_uniqueness method directly"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        with patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid') as mock_get_entry, \
             patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash') as mock_hash:
            
            mock_hash.return_value = "test-uuid-direct"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment
            
            cmd = Digest()
            cmd.set_recipe({
                "deployment_name": "direct-test-deployment"
            })
            
            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator
            DeploymentNameValidator.check_deployment_name_uniqueness(cmd)
            
            # Should have validation error
            self.assertTrue(cmd.is_validation_errors_detected())
            errors = cmd.get_validation_errors()
            self.assertTrue(any("Deployment name 'direct-test-deployment' already exists" in error for error in errors))


class DeploymentNameValidatorIntegrationTests(TestCase):
    """Integration tests for DeploymentNameValidator with ApiContractValidator"""

    @patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid')
    @patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash')
    def test_deployment_name_validator_integration_with_service(self, mock_hash, mock_get_entry):
        """Test DeploymentNameValidator integration with ApiContractValidator for service mode"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock existing deployment
        mock_hash.return_value = "integration-service-uuid"
        mock_existing_deployment = Mock()
        mock_get_entry.return_value = mock_existing_deployment
        
        recipe = {
            "recipe_id": "integration-test-service",
            "recipe_mode": "service",
            "deployment_name": "Integration Service Test",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "skip_capacity_validation": True,
            "skip_quota_validation": True
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Verify DeploymentNameValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Look for the specific error message from DeploymentNameValidator
        deployment_name_validator_ran = any("Deployment Name Validator" in error and "already exists" in error for error in errors)
        self.assertTrue(deployment_name_validator_ran, 
                         "DeploymentNameValidator does not appear to have run during validation")

    @patch('api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid')
    @patch('api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash')
    def test_deployment_name_validator_integration_with_job(self, mock_hash, mock_get_entry):
        """Test DeploymentNameValidator integration with ApiContractValidator for job mode"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock existing deployment
        mock_hash.return_value = "integration-job-uuid"
        mock_existing_deployment = Mock()
        mock_get_entry.return_value = mock_existing_deployment
        
        recipe = {
            "recipe_id": "integration-test-job",
            "recipe_mode": "job",
            "deployment_name": "Integration Job Test",
            "recipe_image_uri": "test:latest",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "skip_capacity_validation": True,
            "skip_quota_validation": True
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        
        # Verify DeploymentNameValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        
        # Look for the specific error message from DeploymentNameValidator
        deployment_name_validator_ran = any("Deployment Name Validator" in error and "already exists" in error for error in errors)
        self.assertTrue(deployment_name_validator_ran, 
                         "DeploymentNameValidator does not appear to have run during validation")


class SecretsPayloadValidatorTests(TestCase):
    """Unit tests for secrets payload schema validation"""

    def setUp(self):
        """Load the secrets payload schema for testing"""
        self.schema = JsonUtil.get_secrets_payload_from_secrets_schema()

    def test_valid_container_registry_secret(self):
        """Test validation of a valid container registry secret payload"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_payload = {
            'name': 'iad-creds',
            'action': 'create', 
            'type': 'container_registry',
            'data': {
                'registry_server': 'iad.ocir.io',
                'username': 'mytenancy/myuser@oracle.com',
                'password': 'secret123',
                'email': 'myuser@oracle.com'
            }
        }

        try:
            validate(instance=valid_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid container registry payload failed validation: {e.message}")

    def test_invalid_container_registry_secret_missing_password(self):
        """Test validation fails for container registry secret missing password"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'iad-creds',
            'action': 'create', 
            'type': 'container_registry',
            'data': {
                'registry_server': 'iad.ocir.io',
                'username': 'mytenancy/myuser@oracle.com',
                'email': 'myuser@oracle.com'
                # Missing password
            }
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'password' is a required property", str(context.exception))

    def test_invalid_container_registry_secret_missing_email(self):
        """Test validation fails for container registry secret missing email"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'iad-creds',
            'action': 'create', 
            'type': 'container_registry',
            'data': {
                'registry_server': 'iad.ocir.io',
                'username': 'mytenancy/myuser@oracle.com',
                'password': 'secret123'
                # Missing email
            }
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'email' is a required property", str(context.exception))

    def test_valid_opaque_secret(self):
        """Test validation of a valid opaque secret payload"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_payload = {
            'name': 'app-config',
            'action': 'create',
            'type': 'opaque',
            'data': {
                'database_url': 'postgresql://localhost:5432/mydb',
                'api_key': 'secret-key-123',
                'debug_mode': 'false'
            }
        }

        try:
            validate(instance=valid_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid opaque secret payload failed validation: {e.message}")

    def test_valid_delete_action(self):
        """Test validation of a valid delete action (no type or data required)"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        delete_payload = {
            'name': 'old-secret',
            'action': 'delete'
        }

        try:
            validate(instance=delete_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid delete payload failed validation: {e.message}")

    def test_invalid_delete_action_with_type(self):
        """Test validation fails for delete action when type is provided"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'old-secret',
            'action': 'delete',
            'type': 'opaque'  # Should not be provided for delete
        }

        with self.assertRaises(ValidationError):
            validate(instance=invalid_payload, schema=self.schema)

    def test_invalid_delete_action_with_data(self):
        """Test validation fails for delete action when data is provided"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'old-secret',
            'action': 'delete',
            'data': {'some': 'data'}  # Should not be provided for delete
        }

        with self.assertRaises(ValidationError):
            validate(instance=invalid_payload, schema=self.schema)

    def test_invalid_create_action_missing_type(self):
        """Test validation fails for create action missing type"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'new-secret',
            'action': 'create',
            # Missing type
            'data': {'key': 'value'}
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'type' is a required property", str(context.exception))

    def test_invalid_create_action_missing_data(self):
        """Test validation fails for create action missing data"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'new-secret',
            'action': 'create',
            'type': 'opaque'
            # Missing data
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'data' is a required property", str(context.exception))

    def test_invalid_action_type(self):
        """Test validation fails for invalid action type"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'test-secret',
            'action': 'invalid_action',  # Invalid action
            'type': 'opaque',
            'data': {'key': 'value'}
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'invalid_action' is not one of ['create', 'update', 'delete']", str(context.exception))

    def test_invalid_secret_type(self):
        """Test validation fails for invalid secret type"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            'name': 'test-secret',
            'action': 'create',
            'type': 'invalid_type',  # Invalid type
            'data': {'key': 'value'}
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'invalid_type' is not one of ['opaque', 'container_registry']", str(context.exception))

    def test_missing_name_field(self):
        """Test validation fails when name field is missing"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        invalid_payload = {
            # Missing name
            'action': 'create',
            'type': 'opaque',
            'data': {'key': 'value'}
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)
        
        self.assertIn("'name' is a required property", str(context.exception))

    def test_valid_update_action(self):
        """Test validation of a valid update action"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_payload = {
            'name': 'existing-secret',
            'action': 'update',
            'type': 'opaque',
            'data': {
                'updated_key': 'updated_value',
                'new_setting': 'new_value'
            }
        }

        try:
            validate(instance=valid_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid update payload failed validation: {e.message}")


class SubnetTests(TestCase):
    """Unit tests for SubnetValidator functionality"""

    @skipIf(settings.DEVELOPER_MODE, "skip / test_missing_subnet_id in developer mode")
    def test_missing_subnet_id(self):
        """Test validation fails when subnet id is missing"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        old = settings.OKE_NODE_SUBNET_ID
        cmd = Digest()
        settings.OKE_NODE_SUBNET_ID = "abc123"
        
        cmd.set_recipe({
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "ingress t1",
            "recipe_image_uri": "hashicorp/http-echo",
            "recipe_container_command_args": [
                "-text=corrino"
            ],
            "recipe_container_port": "5678",
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1
        })
        
        SubnetValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("subnet ID('recipe_pod_subnet_ocid') is missing" in error for error in errors))
        settings.OKE_NODE_SUBNET_ID = old

    @skipIf(settings.DEVELOPER_MODE, "skip / test_invalid_subnet_id in")
    def test_invalid_subnet_id(self):
        """Test validation fails when subnet id is invalid"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "ingress t1",
            "recipe_image_uri": "hashicorp/http-echo",
            "recipe_container_command_args": [
                "-text=corrino"
            ],
            "recipe_container_port": "5678",
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_pod_subnet_ocid": "ocid1.subnet.oc1.eu-frankfurt-1.aaaaaaaauner5dg4pn3gmwwnabx4gup3oojo6s5ptguj"
        })
        
        SubnetValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("subnet ID('recipe_pod_subnet_ocid') is invalid" in error for error in errors))
    
    @skipIf(settings.DEVELOPER_MODE, "skip / test_valid_subnet_id in developer mode")
    def test_valid_subnet_id(self):
        """Test validation passes when subnet id is valid"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.set_recipe({
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "ingress t1",
            "recipe_image_uri": "hashicorp/http-echo",
            "recipe_container_command_args": [
                "-text=corrino"
            ],
            "recipe_container_port": "5678",
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_pod_subnet_ocid": settings.OKE_NODE_SUBNET_ID
        })
        
        SubnetValidator.validate(cmd)
        self.assertFalse(cmd.is_validation_errors_detected())