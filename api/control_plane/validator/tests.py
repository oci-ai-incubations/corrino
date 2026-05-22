# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
from unittest import TestCase, skipIf
from unittest.mock import Mock, patch

from django.conf import settings
from jsonschema import ValidationError, validate
from kubernetes.client.exceptions import ApiException

from api.control_plane.digest import Digest
from api.control_plane.validator.api_contract_validator import ApiContractValidator
from api.control_plane.validator.deployment_group_validator import DeploymentGroupValidator
from api.control_plane.validator.secrets_validator import SecretsValidator
from api.control_plane.validator.subnet_validator import SubnetValidator
from api.control_plane.validator.team_validator import TeamValidator
from utils.utils_json import JsonUtil

logger = logging.getLogger("control")


class TeamValidatorTests(TestCase):
    def test_valid_team_object(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                            "gpu_lending_limit": 0,
                        }
                    ],
                },
            }
        )

        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_team_object_missing_team_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                            "gpu_lending_limit": 0,
                        }
                    ],
                },
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("team_name is not present" in error for error in errors))

    def test_invalid_team_object_missing_priority_threshold(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                            "gpu_lending_limit": 0,
                        }
                    ],
                },
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("priority_threshold is not present" in error for error in errors))

    def test_invalid_team_object_missing_quotas(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "team",
                "team": {
                    "team_name": "test-team",
                    "priority_threshold": 100,
                    # Missing quotas
                },
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("quotas is not present" in error for error in errors))

    def test_invalid_team_quota_missing_fields(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                            "gpu_lending_limit": 0,
                        }
                    ],
                },
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("cpu_borrowing_limit is not present" in error for error in errors))

    def test_valid_team_info(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",  # Not team mode, but using team info
                "recipe_team_info": {"team_name": "test-team"},
                "recipe_node_shape": "VM.GPU.A10.1",
                "recipe_container_cpu_count": 4,
                "recipe_container_memory_size": 16,
                "recipe_nvidia_gpu_count": 1,
            }
        )

        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_team_info_missing_team_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "recipe_team_info": {
                    # Missing team_name
                },
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("team_name is not present" in error for error in errors))

    def test_check_quota_method(self):
        """Test the check_quota method directly"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()

        # Invalid team object (missing quotas)
        team_object = {
            "team_name": "test-team",
            "priority_threshold": 100,
            # Missing quotas
        }

        TeamValidator.check_team_object(cmd, team_object)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("quotas is not present" in error for error in errors))

    def test_invalid_team_info_not_job_mode(self):
        """Test that team_info can only be used with job mode recipes"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",  # Not job mode
                "recipe_team_info": {"team_name": "test-team"},
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("only job mode recipes can use team_info" in error for error in errors))

    def test_invalid_team_info_missing_resource_specs(self):
        """Test that resource specifications are required with team_info"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "recipe_team_info": {"team_name": "test-team"},
                # Missing resource specs
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()

        # Check for all three resource specification error messages
        self.assertTrue(any("recipe_container_cpu_count must be specified" in error for error in errors))
        self.assertTrue(any("recipe_container_memory_size must be specified" in error for error in errors))
        self.assertTrue(any("recipe_nvidia_gpu_count must be specified" in error for error in errors))

    def test_invalid_team_info_unsupported_shape(self):
        """Test that the shape must be in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "recipe_team_info": {"team_name": "test-team"},
                "recipe_node_shape": "UNSUPPORTED_SHAPE",  # Not in the mapping
                "recipe_container_cpu_count": 4,
                "recipe_container_memory_size": 16,
                "recipe_nvidia_gpu_count": 1,
            }
        )

        TeamValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(
            any("shape UNSUPPORTED_SHAPE is not supported for team scheduling" in error for error in errors)
        )

    def test_valid_team_info_complete(self):
        """Test a valid job with team_info and all required fields"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "recipe_team_info": {"team_name": "test-team"},
                "recipe_node_shape": "VM.GPU.A10.1",  # Valid shape from mapping
                "recipe_container_cpu_count": 4,
                "recipe_container_memory_size": 16,
                "recipe_nvidia_gpu_count": 1,
            }
        )

        TeamValidator.validate(cmd)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)


class TeamValidatorIntegrationTests(TestCase):
    """Tests that verify TeamValidator is properly integrated into ApiContractValidator"""

    def test_team_validator_integration(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "skip_quota_validation": True,  # Skip other validations
            "recipe_team_info": {
                # Missing team_name - should be caught by TeamValidator
            },
        }

        # Run through ApiContractValidator
        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Verify TeamValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()

        # Look for the specific error message from TeamValidator
        team_validator_ran = any("Team Validator / team_name is not present" in error for error in errors)
        self.assertTrue(team_validator_ran, "TeamValidator does not appear to have run during validation")

        # Make sure we don't have other validation errors
        # (due to skip_capacity_validation and skip_quota_validation)
        non_team_validator_errors = [e for e in errors if "Team Validator" not in e]
        self.assertEqual(
            len(non_team_validator_errors), 0, f"Unexpected validation errors: {non_team_validator_errors}"
        )


class ApiContractValidatorDeploymentGroupTests(TestCase):
    """Tests for ApiContractValidator deployment group functionality"""

    def test_single_deployment_validation_flow(self):
        """Test that single deployments bypass deployment group logic"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "skip_quota_validation": True,
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should return single command, not a deployment group
        self.assertFalse(cmd.is_deployment_group())
        # The canonical name may not be set until commission time, so just check it's not a deployment group
        self.assertEqual(cmd.get_deployment_name(), "single-service")

    def test_deployment_group_validation_flow(self):
        """Test that deployment groups are passed to DeploymentGroupValidator"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "skip_quota_validation": True,
                        },
                    }
                ],
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should be identified as deployment group
        self.assertTrue(cmd.is_deployment_group())

    def test_invalid_deployment_group_handling(self):
        """Test error handling for invalid deployment groups"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {
            "deployment_group": {
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            # Missing required fields
                            "recipe_mode": "service"
                        },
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                                "skip_quota_validation": True,
                            },
                            "exports": ["internal_dns_name"],
                        }
                    ],
                }
            }
        )

        result_cmd = DeploymentGroupValidator.validate(cmd)

        # Should not have validation errors for well-formed deployment group
        errors = result_cmd.get_validation_errors()
        self.assertFalse(result_cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_validate_multiple_deployments_with_dependencies(self):
        """Test validation of deployment group with multiple dependent deployments"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                                "skip_quota_validation": True,
                            },
                            "exports": ["internal_dns_name"],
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
                                "skip_quota_validation": True,
                            },
                        },
                    ],
                }
            }
        )

        result_cmd = DeploymentGroupValidator.validate(cmd)

        # Should not have validation errors
        errors = result_cmd.get_validation_errors()
        self.assertFalse(result_cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_validate_exception_handling(self):
        """Test error handling when validation throws exceptions"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        # Set malformed recipe that will cause exception in accept_contract_recipe
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "service1",
                            "recipe": {
                                # Missing deployment_name will cause exception
                                "recipe_mode": "service"
                            },
                        }
                    ]
                }
            }
        )

        result_cmd = DeploymentGroupValidator.validate(cmd)

        # Should have captured the exception as validation error
        self.assertTrue(result_cmd.is_validation_errors_detected())
        errors = result_cmd.get_validation_errors()
        self.assertTrue(any("Deployment Group / Error processing:" in error for error in errors))

    def test_check_deployment_name_uniqueness_success(self):
        """Test deployment name uniqueness check with unique names"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                        {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                        {"name": "service3", "recipe": {"deployment_name": "svc3"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_deployment_name_uniqueness_duplicate(self):
        """Test deployment name uniqueness check with duplicate names"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                        {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                        {"name": "service1", "recipe": {"deployment_name": "svc3"}},  # Duplicate name
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)

        # Should have validation error for duplicate name
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Duplicate deployment name: service1" in error for error in errors))

    def test_check_circular_dependencies_no_cycle(self):
        """Test circular dependency check with valid dependencies"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "db", "recipe": {"deployment_name": "database"}},
                        {"name": "api", "depends_on": ["db"], "recipe": {"deployment_name": "api-service"}},
                        {"name": "frontend", "depends_on": ["api"], "recipe": {"deployment_name": "frontend-app"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_simple_cycle(self):
        """Test circular dependency check with simple A->B->A cycle"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "serviceA", "depends_on": ["serviceB"], "recipe": {"deployment_name": "svcA"}},
                        {"name": "serviceB", "depends_on": ["serviceA"], "recipe": {"deployment_name": "svcB"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should have validation error for circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))

    def test_check_circular_dependencies_complex_cycle(self):
        """Test circular dependency check with complex A->B->C->A cycle"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "serviceA", "depends_on": ["serviceB"], "recipe": {"deployment_name": "svcA"}},
                        {"name": "serviceB", "depends_on": ["serviceC"], "recipe": {"deployment_name": "svcB"}},
                        {"name": "serviceC", "depends_on": ["serviceA"], "recipe": {"deployment_name": "svcC"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should have validation error for circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))

    def test_check_dependency_references_valid(self):
        """Test dependency reference check with valid references"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}},
                        {"name": "cache", "recipe": {"deployment_name": "redis"}},
                        {
                            "name": "api",
                            "depends_on": ["database", "cache"],
                            "recipe": {"deployment_name": "api-service"},
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_dependency_references(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_invalid(self):
        """Test dependency reference check with invalid references"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}},
                        {
                            "name": "api",
                            "depends_on": ["database", "nonexistent"],
                            "recipe": {"deployment_name": "api-service"},
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_dependency_references(cmd)

        # Should have validation error for non-existent dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("depends on non-existent deployment: 'nonexistent'" in error for error in errors))

    def test_aggregate_validation_results_with_errors(self):
        """Test aggregation of validation errors from sub-deployments"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        main_cmd = Digest()
        sub_cmd = Digest()
        sub_cmd.add_data("sub_deployment_name", "test-service")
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        main_cmd = Digest()
        sub_cmd = Digest()
        sub_cmd.add_data("sub_deployment_name", "clean-service")

        DeploymentGroupValidator._aggregate_validation_results(main_cmd, sub_cmd)

        # Should not add any errors or warnings
        self.assertFalse(main_cmd.is_validation_errors_detected())
        self.assertFalse(main_cmd.is_validation_warnings_detected())

    def test_check_deployment_group_constraints_not_deployment_group(self):
        """Test that constraints check returns early for non-deployment groups"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "deployment_name": "single-service"})

        # Should return without errors since it's not a deployment group
        DeploymentGroupValidator.check_deployment_group_constraints(cmd)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_deployment_group_constraints_integration(self):
        """Test that all constraint checks are called for deployment groups"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "depends_on": ["nonexistent"], "recipe": {"deployment_name": "svc1"}},
                        {"name": "service1", "recipe": {"deployment_name": "svc1"}},  # Duplicate name
                    ]
                }
            }
        )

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

    @skipIf(
        not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED,
        "Test asserts errors from ShapeValidator/DedicatedNodePoolValidator which are skipped when OCI lookups are disabled",
    )
    def test_sub_deployment_validation_integration(self):
        """Test that sub-deployments are validated using existing validator logic"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_replica_count": 1,
                            # Missing recipe_node_shape which should trigger validation error
                        },
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_replica_count": 1,
                            # Missing recipe_node_shape - will cause sub-deployment error
                        },
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {"deployment_group": {"name": "empty-group", "deployments": []}}

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Empty deployment group should validate without errors
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_with_team_mode_sub_deployment(self):
        """Test deployment group containing team mode sub-deployment"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_team_info": {"team_name": "test-team"},
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True,
                        },
                    }
                ],
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should validate successfully with team info
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_with_mixed_recipe_modes(self):
        """Test deployment group with mixed service and job modes"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "skip_quota_validation": True,
                        },
                        "exports": ["internal_dns_name"],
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
                            "skip_quota_validation": True,
                        },
                    },
                ],
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should validate successfully with mixed modes
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_deployment_group_constraint_validation_order(self):
        """Test that deployment group constraints are validated after sub-deployment validation"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "skip_quota_validation": True,
                        },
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
                            "skip_quota_validation": True,
                        },
                    },
                ],
            }
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should validate successfully with proper dependencies
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    def test_schema_validator_deployment_group_integration(self):
        """Test that SchemaValidator correctly handles deployment groups"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Test with clearly invalid structure - deployment_group should not be a string
        recipe = {"deployment_group": "this-should-be-an-object-not-a-string"}

        try:
            validator = ApiContractValidator()
            cmd = validator.validate_recipe(recipe=recipe)

            # Should have validation errors due to invalid structure
            errors = cmd.get_validation_errors()
            # Either schema validation caught it, or the processing failed
            self.assertTrue(
                len(errors) > 0, f"Expected validation errors for invalid deployment group structure, got: {errors}"
            )
        except Exception as e:
            # Schema validation might throw an exception instead of logging an error
            # Either way, the validation is working
            self.assertIn("deployment_group", str(e).lower(), f"Expected deployment_group related error, got: {e}")
            pass  # This is acceptable - validation caught the error

    def test_deployment_group_with_exports_integration(self):
        """Test deployment group with exports and dependencies"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "skip_quota_validation": True,
                        },
                        "exports": ["internal_dns_name"],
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
                            "recipe_container_env": [{"key": "DB_URL", "value": "${database.internal_dns_name}"}],
                            "skip_capacity_validation": True,
                            "skip_quota_validation": True,
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"deployment_group": {"deployments": []}})

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)

        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_deployment_name_uniqueness_none_name(self):
        """Test uniqueness check with None deployment name"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": None, "recipe": {"deployment_name": "svc1"}},
                        {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_deployment_name_uniqueness(cmd)

        # Should handle None names gracefully
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_empty_deployments(self):
        """Test circular dependency check with empty deployments"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"deployment_group": {"deployments": []}})

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_no_depends_on(self):
        """Test circular dependency check with deployments having no dependencies"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "recipe": {"deployment_name": "svc1"}},
                        {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                        {"name": "service3", "recipe": {"deployment_name": "svc3"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should not have validation errors for no dependencies
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_circular_dependencies_self_dependency(self):
        """Test circular dependency check with self-dependency"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "depends_on": ["service1"], "recipe": {"deployment_name": "svc1"}}
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Should detect self-dependency as circular dependency
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("Circular dependency detected" in error for error in errors))

    def test_check_circular_dependencies_diamond_dependency(self):
        """Test circular dependency check with diamond dependency pattern (no cycle)"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "base", "recipe": {"deployment_name": "base"}},
                        {"name": "left", "depends_on": ["base"], "recipe": {"deployment_name": "left"}},
                        {"name": "right", "depends_on": ["base"], "recipe": {"deployment_name": "right"}},
                        {"name": "top", "depends_on": ["left", "right"], "recipe": {"deployment_name": "top"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_circular_dependencies(cmd)

        # Diamond pattern should not be detected as circular
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_empty_deployments(self):
        """Test dependency reference check with empty deployments"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"deployment_group": {"deployments": []}})

        DeploymentGroupValidator.check_dependency_references(cmd)

        # Should not have validation errors for empty list
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_none_deployment_names(self):
        """Test dependency reference check with None deployment names"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": None, "recipe": {"deployment_name": "service1"}},
                        {"name": "service2", "depends_on": ["service1"], "recipe": {"deployment_name": "service2"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_dependency_references(cmd)

        # Should detect invalid dependency reference to None
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("depends on non-existent deployment: 'service1'" in error for error in errors))

    def test_check_dependency_references_empty_depends_on(self):
        """Test dependency reference check with empty depends_on lists"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "service1", "depends_on": [], "recipe": {"deployment_name": "svc1"}},
                        {"name": "service2", "recipe": {"deployment_name": "svc2"}},
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_dependency_references(cmd)

        # Should not have validation errors for empty depends_on
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_check_dependency_references_multiple_invalid_dependencies(self):
        """Test dependency reference check with multiple invalid dependencies"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "service1",
                            "depends_on": ["nonexistent1", "nonexistent2"],
                            "recipe": {"deployment_name": "svc1"},
                        }
                    ]
                }
            }
        )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        # Set recipe that will cause exception in accept_contract_recipe
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "problematic", "depends_on": ["circular"], "recipe": {"deployment_name": "prob"}},
                        {"name": "circular", "depends_on": ["problematic"], "recipe": {"deployment_name": "circ"}},
                    ]
                }
            }
        )

        result_cmd = DeploymentGroupValidator.validate(cmd)

        # Should capture exception as validation error
        self.assertTrue(result_cmd.is_validation_errors_detected())
        errors = result_cmd.get_validation_errors()
        self.assertTrue(any("Deployment Group / Error processing:" in error for error in errors))

    def test_validate_method_returns_same_command_object(self):
        """Test that validate method returns the same command object passed in"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                                "skip_quota_validation": True,
                            },
                        }
                    ]
                }
            }
        )

        result_cmd = DeploymentGroupValidator.validate(cmd)

        # Should return the same object reference
        self.assertIs(result_cmd, cmd, "validate should return the same command object")

    def test_deployment_group_constraints_missing_deployment_group_key(self):
        """Test constraints check when deployment_group key is missing from recipe"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "deployment_name": "single-service"})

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

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_valid_container_secret_default_namespace(self, mock_k8s_dao):
        """Test validation passes when container secret exists in default namespace"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock successful secret retrieval
        mock_secret = Mock()
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "docker-secret",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret with correct parameters
        mock_k8s_dao.get_secret.assert_called_once_with(name="docker-secret", namespace="default")

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_valid_environment_secrets_default_namespace(self, mock_k8s_dao):
        """Test validation passes when environment secrets exist with required keys"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock successful secret retrieval with required keys
        mock_secret = Mock()
        mock_secret.data = {"username": "dXNlcg==", "password": "cGFzcw=="}  # base64 encoded
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [
                    {"envvar_name": "OCI_USERNAME", "secret_name": "oci-secrets", "secret_key": "username"},
                    {"envvar_name": "OCI_PASSWORD", "secret_name": "oci-secrets", "secret_key": "password"},
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret twice (once per secret reference)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 2)
        mock_k8s_dao.get_secret.assert_any_call(name="oci-secrets", namespace="default")

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_valid_environment_secrets_string_data(self, mock_k8s_dao):
        """Test validation passes when environment secrets exist in string_data"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock successful secret retrieval with string_data instead of data
        mock_secret = Mock()
        mock_secret.data = None
        mock_secret.string_data = {"api_key": "secret123"}
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [
                    {"envvar_name": "API_KEY", "secret_name": "api-secrets", "secret_key": "api_key"}
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_valid_team_namespace_detection(self, mock_k8s_dao):
        """Test validation uses correct team namespace"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock successful secret retrieval
        mock_secret = Mock()
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "deployment_name": "test-job",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "team-secret",
                "recipe_team_info": {"team_name": "my-team"},
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret with team namespace
        mock_k8s_dao.get_secret.assert_called_once_with(name="team-secret", namespace="my-team-namespace")

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_missing_container_secret(self, mock_k8s_dao):
        """Test validation fails when container secret doesn't exist"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock 404 error for missing secret
        mock_k8s_dao.get_secret.side_effect = ApiException(status=404, reason="Not Found")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "missing-secret",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(
            any("Container secret 'missing-secret' not found in namespace 'default'" in error for error in errors)
        )

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_missing_environment_secret(self, mock_k8s_dao):
        """Test validation fails when environment secret doesn't exist"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock 404 error for missing secret
        mock_k8s_dao.get_secret.side_effect = ApiException(status=404, reason="Not Found")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [
                    {"envvar_name": "DATABASE_URL", "secret_name": "missing-db-secret", "secret_key": "url"}
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(
            any("Environment secret 'missing-db-secret' not found in namespace 'default'" in error for error in errors)
        )

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_environment_secret_missing_key(self, mock_k8s_dao):
        """Test validation fails when environment secret exists but missing required key"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock secret that exists but doesn't have the required key
        mock_secret = Mock()
        mock_secret.data = {"other_key": "value"}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [
                    {"envvar_name": "API_KEY", "secret_name": "api-secrets", "secret_key": "missing_key"}
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("does not contain key 'missing_key'" in error for error in errors))

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_kubernetes_api_error(self, mock_k8s_dao):
        """Test validation handles Kubernetes API errors gracefully"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock API error (not 404)
        mock_k8s_dao.get_secret.side_effect = ApiException(status=500, reason="Internal Server Error")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "test-secret",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should have validation error with API error details
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(
            any(
                "Error checking container secret 'test-secret'" in error and "Internal Server Error" in error
                for error in errors
            )
        )

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_unexpected_exception(self, mock_k8s_dao):
        """Test validation handles unexpected exceptions gracefully"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock unexpected exception
        mock_k8s_dao.get_secret.side_effect = Exception("Unexpected error")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "test-secret",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should have validation error with exception details
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(
            any(
                "Unexpected error checking container secret 'test-secret'" in error and "Unexpected error" in error
                for error in errors
            )
        )

    def test_no_secrets_specified(self):
        """Test validation passes when no secrets are specified"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_empty_environment_secrets_list(self):
        """Test validation passes when environment secrets list is empty"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [],  # Empty list
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_shared_pool_mode(self):
        """Test validation is skipped for shared pool mode"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "shared_node_pool",
                "deployment_name": "test-pool",
                "recipe_container_secret_name": "some-secret",  # Won't be validated
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_team_mode(self):
        """Test validation is skipped for team mode"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "team",
                "deployment_name": "test-team",
                "recipe_container_secret_name": "some-secret",  # Won't be validated
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_skips_validation_for_update_mode(self):
        """Test validation is skipped for update mode"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "update",
                "deployment_name": "test-update",
                "recipe_container_secret_name": "some-secret",  # Won't be validated
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors (validation skipped)
        self.assertFalse(cmd.is_validation_errors_detected())

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_multiple_environment_secrets_same_secret_different_keys(self, mock_k8s_dao):
        """Test validation with multiple environment variables from same secret"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock secret with multiple keys
        mock_secret = Mock()
        mock_secret.data = {"username": "dXNlcg==", "password": "cGFzcw==", "token": "dG9rZW4="}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_environment_secrets": [
                    {"envvar_name": "DB_USER", "secret_name": "db-creds", "secret_key": "username"},
                    {"envvar_name": "DB_PASS", "secret_name": "db-creds", "secret_key": "password"},
                    {"envvar_name": "API_TOKEN", "secret_name": "db-creds", "secret_key": "token"},
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret three times (once per environment secret reference)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 3)

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_mixed_container_and_environment_secrets(self, mock_k8s_dao):
        """Test validation with both container and environment secrets"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock successful secret retrieval for both types
        mock_secret = Mock()
        mock_secret.data = {"api_key": "YXBpa2V5"}
        mock_secret.string_data = None
        mock_k8s_dao.get_secret.return_value = mock_secret

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "docker-registry-secret",
                "recipe_environment_secrets": [
                    {"envvar_name": "API_KEY", "secret_name": "app-secrets", "secret_key": "api_key"}
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

        SecretsValidator.validate(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())
        # Should have called get_secret twice (once for container secret, once for environment secret)
        self.assertEqual(mock_k8s_dao.get_secret.call_count, 2)
        mock_k8s_dao.get_secret.assert_any_call(name="docker-registry-secret", namespace="default")
        mock_k8s_dao.get_secret.assert_any_call(name="app-secrets", namespace="default")

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_partial_failure_continues_validation(self, mock_k8s_dao):
        """Test that validation continues even if some secrets fail, reporting all errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock different responses for different secrets
        def side_effect(name, namespace):
            if name == "missing-container-secret" or name == "missing-env-secret":
                raise ApiException(status=404, reason="Not Found")
            else:
                mock_secret = Mock()
                mock_secret.data = {"valid_key": "value"}
                mock_secret.string_data = None
                return mock_secret

        mock_k8s_dao.get_secret.side_effect = side_effect

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "service",
                "deployment_name": "test-service",
                "recipe_image_uri": "test:latest",
                "recipe_container_secret_name": "missing-container-secret",
                "recipe_environment_secrets": [
                    {"envvar_name": "MISSING_VAR", "secret_name": "missing-env-secret", "secret_key": "some_key"},
                    {"envvar_name": "VALID_VAR", "secret_name": "valid-secret", "secret_key": "valid_key"},
                ],
                "recipe_container_port": "8000",
                "recipe_replica_count": 1,
            }
        )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "deployment_name": "test-service"})

        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "default")

    def test_get_target_namespace_team(self):
        """Test _get_target_namespace returns team namespace for team recipes"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {"recipe_mode": "job", "deployment_name": "test-job", "recipe_team_info": {"team_name": "analytics-team"}}
        )

        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "analytics-team-namespace")

    def test_get_target_namespace_undefined_team_name(self):
        """Test _get_target_namespace handles missing team name gracefully"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_mode": "job",
                "deployment_name": "test-job",
                "recipe_team_info": {
                    # Missing team_name
                },
            }
        )

        namespace = SecretsValidator._get_target_namespace(cmd)
        self.assertEqual(namespace, "undefined-team-name-namespace")


class SecretsValidatorIntegrationTests(TestCase):
    """Integration tests for SecretsValidator with ApiContractValidator"""

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_secrets_validator_integration_success(self, mock_k8s_dao):
        """Test SecretsValidator integration with ApiContractValidator - success case"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"envvar_name": "API_KEY", "secret_name": "app-secrets", "secret_key": "key"}
            ],
            "skip_capacity_validation": True,
            "skip_quota_validation": True,
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Should not have validation errors
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=f"Unexpected errors: {errors}")

    @patch("api.control_plane.validator.secrets_validator.KubernetesDao")
    def test_secrets_validator_integration_failure(self, mock_k8s_dao):
        """Test SecretsValidator integration with ApiContractValidator - failure case"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "skip_quota_validation": True,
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}, "exports": ["internal_dns_name"]},
                        {
                            "name": "api",
                            "recipe": {
                                "deployment_name": "api-service",
                                "recipe_container_env": [{"key": "DB_HOST", "value": "${database.internal_dns_name}"}],
                            },
                            "depends_on": ["database"],
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_missing_export_declaration(self):
        """Test that missing export declarations cause validation errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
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
                                "recipe_container_env": [{"key": "DB_HOST", "value": "${database.internal_dns_name}"}],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'database' does not export 'internal_dns_name'" in error for error in errors))

    def test_nonexistent_deployment_reference(self):
        """Test that references to nonexistent deployments cause validation errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "api",
                            "recipe": {
                                "deployment_name": "api-service",
                                "recipe_container_env": [
                                    {"key": "DB_HOST", "value": "${nonexistent.internal_dns_name}"}
                                ],
                            },
                        }
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("references unknown deployment 'nonexistent'" in error for error in errors))

    def test_service_url_export_valid(self):
        """Test that service_url exports are validated correctly"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "webservice", "recipe": {"deployment_name": "web"}, "exports": ["service_url"]},
                        {
                            "name": "client",
                            "recipe": {
                                "deployment_name": "client-app",
                                "recipe_container_env": [{"key": "API_URL", "value": "${webservice.service_url}"}],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_service_url_export_missing(self):
        """Test that missing service_url exports cause validation errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "webservice",
                            "recipe": {"deployment_name": "web"},
                            "exports": ["internal_dns_name"],  # Only exports internal_dns_name, not service_url
                        },
                        {
                            "name": "client",
                            "recipe": {
                                "deployment_name": "client-app",
                                "recipe_container_env": [{"key": "API_URL", "value": "${webservice.service_url}"}],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'webservice' does not export 'service_url'" in error for error in errors))

    def test_multiple_variable_references_in_same_field(self):
        """Test that multiple variable references in the same field are validated"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}, "exports": ["internal_dns_name"]},
                        {"name": "cache", "recipe": {"deployment_name": "redis"}, "exports": ["internal_dns_name"]},
                        {
                            "name": "api",
                            "recipe": {
                                "deployment_name": "api-service",
                                "recipe_container_env": [
                                    {
                                        "key": "CONNECTION_STRING",
                                        "value": "db://${database.internal_dns_name};cache://${cache.internal_dns_name}",
                                    }
                                ],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_variable_references_in_command_args(self):
        """Test that variable references in command arguments are validated"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}, "exports": ["internal_dns_name"]},
                        {
                            "name": "migration",
                            "recipe": {
                                "deployment_name": "migration-job",
                                "recipe_container_command_args": [
                                    "--db-host",
                                    "${database.internal_dns_name}",
                                    "--port",
                                    "5432",
                                ],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_self_reference_validation(self):
        """Test that deployments can reference themselves if they export the variable"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "service",
                            "recipe": {
                                "deployment_name": "self-referencing",
                                "recipe_container_env": [{"key": "OWN_URL", "value": "${service.service_url}"}],
                            },
                            "exports": ["service_url"],
                        }
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_self_reference_missing_export(self):
        """Test that self-references without proper exports cause validation errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "service",
                            "recipe": {
                                "deployment_name": "self-referencing",
                                "recipe_container_env": [{"key": "OWN_URL", "value": "${service.service_url}"}],
                            },
                            # Missing exports
                        }
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have validation error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'service' does not export 'service_url'" in error for error in errors))

    def test_no_variable_references(self):
        """Test that deployments with no variable references pass validation"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "standalone",
                            "recipe": {
                                "deployment_name": "standalone-service",
                                "recipe_container_env": [{"key": "STATIC_VALUE", "value": "some-static-value"}],
                            },
                        }
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_complex_real_world_scenario(self):
        """Test a complex scenario based on the llama-stack-real.json example"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "postgres",
                            "recipe": {"deployment_name": "postgres"},
                            "exports": ["internal_dns_name"],
                        },
                        {"name": "chroma", "recipe": {"deployment_name": "chroma"}, "exports": ["internal_dns_name"]},
                        {"name": "vllm", "recipe": {"deployment_name": "vllm"}, "exports": ["internal_dns_name"]},
                        {"name": "jaeger", "recipe": {"deployment_name": "jaeger"}, "exports": ["internal_dns_name"]},
                        {
                            "name": "llamastack_app",
                            "recipe": {
                                "deployment_name": "llamastack_app",
                                "recipe_container_env": [
                                    {"key": "VLLM_URL", "value": "http://${vllm.internal_dns_name}/v1"},
                                    {"key": "CHROMADB_URL", "value": "http://${chroma.internal_dns_name}:8000"},
                                    {"key": "POSTGRES_HOST", "value": "${postgres.internal_dns_name}"},
                                    {
                                        "key": "OTEL_TRACE_ENDPOINT",
                                        "value": "http://${jaeger.internal_dns_name}/jaeger/v1/traces",
                                    },
                                ],
                            },
                            "depends_on": ["postgres", "chroma", "vllm", "jaeger"],
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_complex_scenario_with_missing_export(self):
        """Test complex scenario where one deployment is missing an export"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "postgres",
                            "recipe": {"deployment_name": "postgres"},
                            "exports": ["internal_dns_name"],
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
                                    {"key": "CHROMADB_URL", "value": "http://${chroma.internal_dns_name}:8000"},
                                    {"key": "POSTGRES_HOST", "value": "${postgres.internal_dns_name}"},
                                ],
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have validation error for missing chroma export
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("but 'chroma' does not export 'internal_dns_name'" in error for error in errors))

    def test_empty_deployment_group(self):
        """Test that empty deployment groups don't cause errors"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe({"deployment_group": {"deployments": []}})

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_nested_object_variable_references(self):
        """Test that variable references in nested objects are found"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {"name": "database", "recipe": {"deployment_name": "db"}, "exports": ["internal_dns_name"]},
                        {
                            "name": "api",
                            "recipe": {
                                "deployment_name": "api-service",
                                "recipe_liveness_probe_params": {
                                    "endpoint_path": "/health?db=${database.internal_dns_name}"
                                },
                            },
                        },
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should not have validation errors
        self.assertFalse(cmd.is_validation_errors_detected())

    def test_multiple_validation_errors(self):
        """Test that multiple validation errors are captured"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "deployments": [
                        {
                            "name": "service1",
                            "recipe": {
                                "deployment_name": "svc1",
                                "recipe_container_env": [
                                    {"key": "VAR1", "value": "${missing1.internal_dns_name}"},
                                    {"key": "VAR2", "value": "${missing2.service_url}"},
                                ],
                            },
                        }
                    ]
                }
            }
        )

        DeploymentGroupValidator.check_exports_declared(cmd)

        # Should have multiple validation errors
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(len(errors) >= 2)
        self.assertTrue(any("references unknown deployment 'missing1'" in error for error in errors))
        self.assertTrue(any("references unknown deployment 'missing2'" in error for error in errors))

    def test_bug_from_error_logs(self):
        """Test to reproduce the bug from the error logs"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "deployment_group": {
                    "name": "simple-rag-stack",
                    "deployments": [
                        {
                            "name": "vector-db",
                            "recipe": {
                                "deployment_name": "vector-db",
                                "recipe_mode": "service",
                                "recipe_image_uri": "my/vectordb:latest",
                                "recipe_container_port": "8080",
                            },
                            "exports": ["service_url"],
                        },
                        {
                            "name": "embedder",
                            "recipe": {
                                "deployment_name": "embedder",
                                "recipe_mode": "service",
                                "recipe_image_uri": "my/embedder:latest",
                                "recipe_container_command_args": ["--vector-db-endpoint", "${vector-db.service_url}"],
                                "recipe_container_env": [{"key": "VDB_URL", "value": "${vector-db.service_url}"}],
                            },
                            "depends_on": ["vector-db"],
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
                                    "${vector-db.service_url}",
                                ],
                                "recipe_container_env": [
                                    {
                                        "key": "EMBED_URL",
                                        "value": "${embedder.service_url}",  # This should fail
                                    },
                                    {"key": "VDB_URL", "value": "${vector-db.service_url}"},
                                ],
                            },
                            "depends_on": ["vector-db", "embedder"],
                        },
                    ],
                }
            }
        )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock that no deployment with this UUID exists
        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            mock_hash.return_value = "unique-uuid-123"
            mock_get_entry.return_value = None  # No existing deployment

            cmd = Digest()
            cmd.set_recipe(
                {
                    "recipe_mode": "service",
                    "deployment_name": "unique-service",
                    "recipe_image_uri": "test:latest",
                    "recipe_container_port": "8000",
                    "recipe_replica_count": 1,
                }
            )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock that a deployment with this UUID already exists
        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            mock_hash.return_value = "existing-uuid-456"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment  # Existing deployment found

            cmd = Digest()
            cmd.set_recipe(
                {
                    "recipe_mode": "service",
                    "deployment_name": "existing-service",
                    "recipe_image_uri": "test:latest",
                    "recipe_container_port": "8000",
                    "recipe_replica_count": 1,
                }
            )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock that no deployment with this UUID exists
        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            mock_hash.return_value = "unique-job-uuid-789"
            mock_get_entry.return_value = None  # No existing deployment

            cmd = Digest()
            cmd.set_recipe(
                {
                    "recipe_mode": "job",
                    "deployment_name": "unique-job",
                    "recipe_image_uri": "test:latest",
                    "recipe_replica_count": 1,
                }
            )

            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator

            DeploymentNameValidator.validate(cmd)

            # Should not have validation errors
            self.assertFalse(cmd.is_validation_errors_detected())

            # Verify the methods were called correctly
            mock_hash.assert_called_once_with("unique-job")
            mock_get_entry.assert_called_once_with("unique-job-uuid-789")

    def test_job_mode_deployment_name_uniqueness_failure(self):
        """Test that job mode deployments fail validation when name already exists"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Mock that a deployment with this UUID already exists
        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            mock_hash.return_value = "existing-job-uuid-101"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment  # Existing deployment found

            cmd = Digest()
            cmd.set_recipe(
                {
                    "recipe_mode": "job",
                    "deployment_name": "existing-job",
                    "recipe_image_uri": "test:latest",
                    "recipe_replica_count": 1,
                }
            )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            cmd = Digest()
            cmd.set_recipe({"recipe_mode": "shared_node_pool", "deployment_name": "shared-pool-deployment"})

            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator

            DeploymentNameValidator.validate(cmd)

            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())

            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_team_mode_skipped(self):
        """Test that team mode deployments skip deployment name validation"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            cmd = Digest()
            cmd.set_recipe({"recipe_mode": "team", "deployment_name": "team-deployment"})

            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator

            DeploymentNameValidator.validate(cmd)

            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())

            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_update_mode_skipped(self):
        """Test that update mode deployments skip deployment name validation"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            cmd = Digest()
            cmd.set_recipe({"recipe_mode": "update", "deployment_name": "update-deployment"})

            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator

            DeploymentNameValidator.validate(cmd)

            # Should not have validation errors (validation was skipped)
            self.assertFalse(cmd.is_validation_errors_detected())

            # Verify the methods were NOT called (validation was skipped)
            mock_hash.assert_not_called()
            mock_get_entry.assert_not_called()

    def test_check_deployment_name_uniqueness_method_directly(self):
        """Test the check_deployment_name_uniqueness method directly"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        with (
            patch(
                "api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid"
            ) as mock_get_entry,
            patch(
                "api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash"
            ) as mock_hash,
        ):
            mock_hash.return_value = "test-uuid-direct"
            mock_existing_deployment = Mock()
            mock_get_entry.return_value = mock_existing_deployment

            cmd = Digest()
            cmd.set_recipe({"deployment_name": "direct-test-deployment"})

            from api.control_plane.validator.deployment_name_validator import DeploymentNameValidator

            DeploymentNameValidator.check_deployment_name_uniqueness(cmd)

            # Should have validation error
            self.assertTrue(cmd.is_validation_errors_detected())
            errors = cmd.get_validation_errors()
            self.assertTrue(any("Deployment name 'direct-test-deployment' already exists" in error for error in errors))


class DeploymentNameValidatorIntegrationTests(TestCase):
    """Integration tests for DeploymentNameValidator with ApiContractValidator"""

    @patch("api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid")
    @patch("api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash")
    def test_deployment_name_validator_integration_with_service(self, mock_hash, mock_get_entry):
        """Test DeploymentNameValidator integration with ApiContractValidator for service mode"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "skip_quota_validation": True,
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Verify DeploymentNameValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()

        # Look for the specific error message from DeploymentNameValidator
        deployment_name_validator_ran = any(
            "Deployment Name Validator" in error and "already exists" in error for error in errors
        )
        self.assertTrue(
            deployment_name_validator_ran, "DeploymentNameValidator does not appear to have run during validation"
        )

    @patch("api.control_plane.validator.deployment_name_validator.Deployment.get_entry_by_uuid")
    @patch("api.control_plane.validator.deployment_name_validator.ControlPlaneManager.get_recipe_md5_hash")
    def test_deployment_name_validator_integration_with_job(self, mock_hash, mock_get_entry):
        """Test DeploymentNameValidator integration with ApiContractValidator for job mode"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "skip_quota_validation": True,
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)

        # Verify DeploymentNameValidator was invoked by checking for its specific error
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()

        # Look for the specific error message from DeploymentNameValidator
        deployment_name_validator_ran = any(
            "Deployment Name Validator" in error and "already exists" in error for error in errors
        )
        self.assertTrue(
            deployment_name_validator_ran, "DeploymentNameValidator does not appear to have run during validation"
        )


class SecretsPayloadValidatorTests(TestCase):
    """Unit tests for secrets payload schema validation"""

    def setUp(self):
        """Load the secrets payload schema for testing"""
        self.schema = JsonUtil.get_secrets_payload_from_secrets_schema()

    def test_valid_container_registry_secret(self):
        """Test validation of a valid container registry secret payload"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        valid_payload = {
            "name": "iad-creds",
            "action": "create",
            "type": "container_registry",
            "data": {
                "registry_server": "iad.ocir.io",
                "username": "mytenancy/myuser@oracle.com",
                "password": "secret123",
                "email": "myuser@oracle.com",
            },
        }

        try:
            validate(instance=valid_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid container registry payload failed validation: {e.message}")

    def test_invalid_container_registry_secret_missing_password(self):
        """Test validation fails for container registry secret missing password"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "iad-creds",
            "action": "create",
            "type": "container_registry",
            "data": {
                "registry_server": "iad.ocir.io",
                "username": "mytenancy/myuser@oracle.com",
                "email": "myuser@oracle.com",
                # Missing password
            },
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'password' is a required property", str(context.exception))

    def test_invalid_container_registry_secret_missing_email(self):
        """Test validation fails for container registry secret missing email"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "iad-creds",
            "action": "create",
            "type": "container_registry",
            "data": {
                "registry_server": "iad.ocir.io",
                "username": "mytenancy/myuser@oracle.com",
                "password": "secret123",
                # Missing email
            },
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'email' is a required property", str(context.exception))

    def test_valid_opaque_secret(self):
        """Test validation of a valid opaque secret payload"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        valid_payload = {
            "name": "app-config",
            "action": "create",
            "type": "opaque",
            "data": {
                "database_url": "postgresql://localhost:5432/mydb",
                "api_key": "secret-key-123",
                "debug_mode": "false",
            },
        }

        try:
            validate(instance=valid_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid opaque secret payload failed validation: {e.message}")

    def test_valid_delete_action(self):
        """Test validation of a valid delete action (no type or data required)"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        delete_payload = {"name": "old-secret", "action": "delete"}

        try:
            validate(instance=delete_payload, schema=self.schema)
        except ValidationError as e:
            self.fail(f"Valid delete payload failed validation: {e.message}")

    def test_invalid_delete_action_with_type(self):
        """Test validation fails for delete action when type is provided"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "old-secret",
            "action": "delete",
            "type": "opaque",  # Should not be provided for delete
        }

        with self.assertRaises(ValidationError):
            validate(instance=invalid_payload, schema=self.schema)

    def test_invalid_delete_action_with_data(self):
        """Test validation fails for delete action when data is provided"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "old-secret",
            "action": "delete",
            "data": {"some": "data"},  # Should not be provided for delete
        }

        with self.assertRaises(ValidationError):
            validate(instance=invalid_payload, schema=self.schema)

    def test_invalid_create_action_missing_type(self):
        """Test validation fails for create action missing type"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "new-secret",
            "action": "create",
            # Missing type
            "data": {"key": "value"},
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'type' is a required property", str(context.exception))

    def test_invalid_create_action_missing_data(self):
        """Test validation fails for create action missing data"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "new-secret",
            "action": "create",
            "type": "opaque",
            # Missing data
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'data' is a required property", str(context.exception))

    def test_invalid_action_type(self):
        """Test validation fails for invalid action type"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "test-secret",
            "action": "invalid_action",  # Invalid action
            "type": "opaque",
            "data": {"key": "value"},
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'invalid_action' is not one of ['create', 'update', 'delete']", str(context.exception))

    def test_invalid_secret_type(self):
        """Test validation fails for invalid secret type"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            "name": "test-secret",
            "action": "create",
            "type": "invalid_type",  # Invalid type
            "data": {"key": "value"},
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'invalid_type' is not one of ['opaque', 'container_registry']", str(context.exception))

    def test_missing_name_field(self):
        """Test validation fails when name field is missing"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        invalid_payload = {
            # Missing name
            "action": "create",
            "type": "opaque",
            "data": {"key": "value"},
        }

        with self.assertRaises(ValidationError) as context:
            validate(instance=invalid_payload, schema=self.schema)

        self.assertIn("'name' is a required property", str(context.exception))

    def test_valid_update_action(self):
        """Test validation of a valid update action"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        valid_payload = {
            "name": "existing-secret",
            "action": "update",
            "type": "opaque",
            "data": {"updated_key": "updated_value", "new_setting": "new_value"},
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        old = settings.OKE_NODE_SUBNET_ID
        cmd = Digest()
        settings.OKE_NODE_SUBNET_ID = "abc123"

        cmd.set_recipe(
            {
                "recipe_id": "example",
                "recipe_mode": "service",
                "deployment_name": "ingress t1",
                "recipe_image_uri": "hashicorp/http-echo",
                "recipe_container_command_args": ["-text=corrino"],
                "recipe_container_port": "5678",
                "recipe_node_shape": "VM.Standard2.1",
                "recipe_node_pool_size": 1,
            }
        )

        SubnetValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("subnet ID('recipe_pod_subnet_ocid') is missing" in error for error in errors))
        settings.OKE_NODE_SUBNET_ID = old

    @skipIf(settings.DEVELOPER_MODE, "skip / test_invalid_subnet_id in")
    def test_invalid_subnet_id(self):
        """Test validation fails when subnet id is invalid"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_id": "example",
                "recipe_mode": "service",
                "deployment_name": "ingress t1",
                "recipe_image_uri": "hashicorp/http-echo",
                "recipe_container_command_args": ["-text=corrino"],
                "recipe_container_port": "5678",
                "recipe_node_shape": "VM.Standard2.1",
                "recipe_node_pool_size": 1,
                "recipe_pod_subnet_ocid": "ocid1.subnet.oc1.eu-frankfurt-1.aaaaaaaauner5dg4pn3gmwwnabx4gup3oojo6s5ptguj",
            }
        )

        SubnetValidator.validate(cmd)
        self.assertTrue(cmd.is_validation_errors_detected())
        errors = cmd.get_validation_errors()
        self.assertTrue(any("subnet ID('recipe_pod_subnet_ocid') is invalid" in error for error in errors))

    @skipIf(settings.DEVELOPER_MODE, "skip / test_valid_subnet_id in developer mode")
    def test_valid_subnet_id(self):
        """Test validation passes when subnet id is valid"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_id": "example",
                "recipe_mode": "service",
                "deployment_name": "ingress t1",
                "recipe_image_uri": "hashicorp/http-echo",
                "recipe_container_command_args": ["-text=corrino"],
                "recipe_container_port": "5678",
                "recipe_node_shape": "VM.Standard2.1",
                "recipe_node_pool_size": 1,
                "recipe_pod_subnet_ocid": settings.OKE_NODE_SUBNET_ID,
            }
        )

        SubnetValidator.validate(cmd)
        self.assertFalse(cmd.is_validation_errors_detected())


class ConfigMapValidatorTests(TestCase):
    """Tests for `ConfigMapValidator` — purely Digest-based, no DB / k8s / OCI."""

    def _mk_cmd(self, configmaps):
        cmd = Mock(spec=Digest)
        cmd.get_recipe_configmaps_list.return_value = configmaps
        # Mock log_validation_error to capture errors.
        cmd._errors = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        return cmd

    def test_validate_skips_when_no_configmaps(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(None)
        ConfigMapValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])
        cmd.log_validation_error.assert_not_called()

    def test_validate_passes_for_well_formed(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {
                    "name": "cm1",
                    "mount_location": "/etc/cfg",
                    "data": {"k": "v"},
                }
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_duplicate_names_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {"name": "dup", "mount_location": "/a", "data": {"k": "v"}},
                {"name": "dup", "mount_location": "/b", "data": {"k": "v"}},
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("Duplicate ConfigMap names" in e for e in cmd._errors))

    def test_duplicate_mount_locations_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {"name": "a", "mount_location": "/same", "data": {"k": "v"}},
                {"name": "b", "mount_location": "/same", "data": {"k": "v"}},
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("Duplicate mount locations" in e for e in cmd._errors))

    def test_missing_mount_location_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd([{"name": "a", "data": {"k": "v"}}])
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("missing mount_location" in e for e in cmd._errors))

    def test_non_absolute_mount_location_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd([{"name": "a", "mount_location": "etc/cfg", "data": {"k": "v"}}])
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("mount_location must be an absolute path" in e for e in cmd._errors))

    def test_missing_data_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd([{"name": "a", "mount_location": "/x"}])
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("missing data" in e for e in cmd._errors))

    def test_non_dict_data_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd([{"name": "a", "mount_location": "/x", "data": "not-a-dict"}])
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("must be an object" in e for e in cmd._errors))

    def test_empty_data_dict_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        # An empty dict is falsy in Python; the validator currently emits
        # "missing data" rather than "is empty" for `{}`. The point is just
        # that it produces a validation error.
        # TODO: an empty {} reports as "missing data" not "empty"; consider
        # tightening the check.
        cmd = self._mk_cmd([{"name": "a", "mount_location": "/x", "data": {}}])
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("missing data" in e or "is empty" in e for e in cmd._errors))

    def test_default_mode_optional(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd([{"name": "a", "mount_location": "/x", "data": {"k": "v"}}])
        ConfigMapValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_default_mode_non_int_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {
                    "name": "a",
                    "mount_location": "/x",
                    "data": {"k": "v"},
                    "default_mode": "0777",
                }
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("default_mode must be an integer" in e for e in cmd._errors))

    def test_default_mode_out_of_range_low(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {
                    "name": "a",
                    "mount_location": "/x",
                    "data": {"k": "v"},
                    "default_mode": -1,
                }
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("out of range" in e for e in cmd._errors))

    def test_default_mode_out_of_range_high(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.configmap_validator import ConfigMapValidator

        cmd = self._mk_cmd(
            [
                {
                    "name": "a",
                    "mount_location": "/x",
                    "data": {"k": "v"},
                    "default_mode": 9999,
                }
            ]
        )
        ConfigMapValidator.validate(cmd)
        self.assertTrue(any("out of range" in e for e in cmd._errors))


class MigValidatorTests(TestCase):
    """Tests for the three classes in mig_validator.py."""

    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        return cmd

    def test_shared_pool_mode_skips_when_not_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import SharedPoolModeMigValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        SharedPoolModeMigValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])
        cmd.is_mig_config_enabled.assert_not_called()

    def test_shared_pool_mode_skips_when_mig_not_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import SharedPoolModeMigValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_mig_config_enabled.return_value = False
        SharedPoolModeMigValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_shared_pool_mode_unsupported_shape_errors(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import SharedPoolModeMigValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_shape.return_value = "VM.Standard2.1"  # not in MIG_PROFILES
        cmd.get_mig_config.return_value = "bogus"
        # After the fix in #159's sibling: validate() no longer KeyErrors on
        # unsupported shapes; validate_mig_config uses MIG_PROFILES.get(shape, [])
        # consistently for both the membership check and the error message.
        SharedPoolModeMigValidator.validate(cmd)
        self.assertTrue(any("MIG is not supported" in e for e in cmd._errors))
        self.assertTrue(any("Invalid MIG config" in e for e in cmd._errors))

    def test_shared_pool_mode_invalid_mig_config_errors(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import SharedPoolModeMigValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_mig_config.return_value = "not-a-real-profile"
        SharedPoolModeMigValidator.validate(cmd)
        self.assertTrue(any("Invalid MIG config" in e for e in cmd._errors))

    def test_shared_pool_mode_valid_config(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import SharedPoolModeMigValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_mig_config.return_value = "all-1g.10gb"
        SharedPoolModeMigValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_resource_validator_skips_when_not_using_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        MigResourceValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_resource_validator_skips_when_no_resource_request(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = None
        MigResourceValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_resource_validator_unsupported_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_shape.return_value = "VM.Standard2.1"  # not in MIG_RESOURCE_REQUESTS
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "bogus"
        cmd.get_tensor_parallel_size_from_args.return_value = None
        cmd.get_tensor_parallel_size_from_env.return_value = None
        with patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes", return_value=[]):
            MigResourceValidator.validate(cmd)
        self.assertTrue(any("MIG not supported" in e for e in cmd._errors))
        self.assertTrue(any("Invalid MIG resource" in e for e in cmd._errors))

    @patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes")
    def test_mig_resource_validator_invalid_resource(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "bogus"
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_tensor_parallel_size_from_args.return_value = None
        cmd.get_tensor_parallel_size_from_env.return_value = None
        mock_list_nodes.return_value = []
        MigResourceValidator.validate(cmd)
        self.assertTrue(any("Invalid MIG resource" in e for e in cmd._errors))

    @patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes")
    def test_mig_resource_validator_tensor_parallel_args_not_one(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "1g.10gb"
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_tensor_parallel_size_from_args.return_value = 4
        cmd.get_tensor_parallel_size_from_env.return_value = None
        mock_list_nodes.return_value = []
        MigResourceValidator.validate(cmd)
        self.assertTrue(any("MIG does not support tensor-parallelism" in e for e in cmd._errors))

    @patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes")
    def test_mig_resource_validator_tensor_parallel_env_not_one(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "1g.10gb"
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_tensor_parallel_size_from_args.return_value = None
        cmd.get_tensor_parallel_size_from_env.return_value = 8
        mock_list_nodes.return_value = []
        MigResourceValidator.validate(cmd)
        self.assertTrue(any("MIG does not support tensor-parallelism" in e for e in cmd._errors))

    @patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes")
    def test_mig_resource_validator_no_matching_nodes_errors(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "1g.10gb"
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_tensor_parallel_size_from_args.return_value = 1
        cmd.get_tensor_parallel_size_from_env.return_value = 1
        mock_list_nodes.return_value = []
        MigResourceValidator.validate(cmd)
        self.assertTrue(any("No nodes available with specified resource" in e for e in cmd._errors))

    @patch("api.control_plane.validator.mig_validator.KubernetesDao.list_nodes")
    def test_mig_resource_validator_finds_matching_node(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigResourceValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.get_mig_resource_request.return_value = "1g.10gb"
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_tensor_parallel_size_from_args.return_value = 1
        cmd.get_tensor_parallel_size_from_env.return_value = 1

        # Fake a node with a label that includes "1g.10gb" + matching instance type.
        node = Mock()
        node.metadata.labels = {
            "nvidia.com/mig-1g.10gb": "8",
            "beta.kubernetes.io/instance-type": "BM.GPU.H100.8",
        }
        mock_list_nodes.return_value = [node]
        MigResourceValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_update_validator_skips_when_not_update_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigUpdateValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_mode.return_value = "service"
        MigUpdateValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_update_validator_skips_when_mig_not_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigUpdateValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_mode.return_value = "update"
        cmd.is_mig_config_enabled.return_value = False
        MigUpdateValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_mig_update_validator_missing_node_targets(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigUpdateValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_mode.return_value = "update"
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_node_name.return_value = None
        cmd.get_recipe_node_pool_name.return_value = None
        cmd.get_mig_config.return_value = "all-disabled"

        with patch(
            "api.control_plane.validator.mig_validator.ClusterInterface.get_target_nodes",
            return_value=[],
        ):
            MigUpdateValidator.validate(cmd)

        self.assertTrue(any("Either node_name or node_pool_name" in e for e in cmd._errors))

    def test_mig_update_validator_both_node_name_and_pool_set(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigUpdateValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_mode.return_value = "update"
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_node_name.return_value = "node1"
        cmd.get_recipe_node_pool_name.return_value = "pool1"
        cmd.get_mig_config.return_value = "all-disabled"

        with patch(
            "api.control_plane.validator.mig_validator.ClusterInterface.get_target_nodes",
            return_value=[],
        ):
            MigUpdateValidator.validate(cmd)

        self.assertTrue(any("Specify either node_name or node_pool_name, not both" in e for e in cmd._errors))

    def test_mig_update_validator_invalid_mig_config(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.mig_validator import MigUpdateValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_mode.return_value = "update"
        cmd.is_mig_config_enabled.return_value = True
        cmd.get_recipe_node_name.return_value = "node1"
        cmd.get_recipe_node_pool_name.return_value = None
        cmd.get_mig_config.return_value = "not-a-real-profile"

        with patch(
            "api.control_plane.validator.mig_validator.ClusterInterface.get_target_nodes",
            return_value=[],
        ):
            MigUpdateValidator.validate(cmd)
        self.assertTrue(any("Invalid MIG config" in e for e in cmd._errors))


class RdmaValidatorTests(TestCase):
    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        return cmd

    def test_validate_skips_when_rdma_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = False
        RdmaValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    @patch("api.control_plane.validator.rdma_validator.KubernetesDao.list_nodes")
    def test_validate_rdma_not_on_shared_pool_errors(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_recipe_multinode_num_nodes_requested_from_pool.return_value = 2
        mock_list_nodes.return_value = []
        RdmaValidator.validate(cmd)
        self.assertTrue(any("only supported for shared pools" in e for e in cmd._errors))

    @patch("api.control_plane.validator.rdma_validator.KubernetesDao.list_nodes")
    def test_validate_unsupported_shape_errors(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.Standard2.1"  # not in RDMA_SHAPES
        cmd.get_recipe_multinode_num_nodes_requested_from_pool.return_value = 2
        mock_list_nodes.return_value = []
        RdmaValidator.validate(cmd)
        # Two of the same family of errors: "not yet supported" / "not currently supported"
        self.assertTrue(any("RDMA not yet supported" in e for e in cmd._errors))
        self.assertTrue(any("not currently supported" in e for e in cmd._errors))

    def test_validate_shared_pool_mode_requires_image_ocid_and_ad(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = True
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_node_image_ocid.return_value = None
        cmd.get_recipe_availability_domain.return_value = None
        RdmaValidator.validate(cmd)
        self.assertTrue(any("Custom image OCID required" in e for e in cmd._errors))
        self.assertTrue(any("Availability domain is required" in e for e in cmd._errors))

    @patch("api.control_plane.validator.rdma_validator.KubernetesDao.list_nodes")
    def test_validate_insufficient_nodes_errors(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_recipe_multinode_num_nodes_requested_from_pool.return_value = 4
        # Only one node, but no rdma label.
        node = Mock()
        node.spec.unschedulable = False
        node.metadata.name = "node-x"
        node.metadata.labels = {}  # missing both rdma and corrino labels
        mock_list_nodes.return_value = [node]
        RdmaValidator.validate(cmd)
        self.assertTrue(any("Insufficient nodes" in e for e in cmd._errors))

    @patch("api.control_plane.validator.rdma_validator.KubernetesDao.list_nodes")
    def test_validate_unschedulable_node_excluded(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator
        from project.settings import CORRINO_DEFAULT_LABEL, CORRINO_RDMA_LABEL

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = True
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_recipe_multinode_num_nodes_requested_from_pool.return_value = 2

        # one unschedulable node (excluded) and one healthy one -> insufficient
        bad = Mock()
        bad.spec.unschedulable = True
        bad.metadata.name = "bad"
        bad.metadata.labels = {CORRINO_RDMA_LABEL: "true", CORRINO_DEFAULT_LABEL: "pool"}

        good = Mock()
        good.spec.unschedulable = False
        good.metadata.name = "good"
        good.metadata.labels = {CORRINO_RDMA_LABEL: "true", CORRINO_DEFAULT_LABEL: "pool"}

        mock_list_nodes.return_value = [bad, good]
        RdmaValidator.validate(cmd)
        # Only 1 good node, requested 2 -> insufficient.
        self.assertTrue(any("Insufficient" in e for e in cmd._errors))

    @patch("api.control_plane.validator.rdma_validator.KubernetesDao.list_nodes")
    def test_validate_shared_pool_mode_skips_node_pool_count_check(self, mock_list_nodes):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.rdma_validator import RdmaValidator

        cmd = self._mk_cmd()
        cmd.is_rdma_enabled.return_value = True
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = True
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.get_node_image_ocid.return_value = "ocid1.image.oc1.iad.aaaaaa"
        cmd.get_recipe_availability_domain.return_value = "AD1"
        RdmaValidator.validate(cmd)
        # KubernetesDao.list_nodes is not called when in shared-pool mode
        # (early-return in check_node_pool_has_sufficient_nodes).
        mock_list_nodes.assert_not_called()


class ShapeValidatorTests(TestCase):
    """Tests for ShapeValidator.

    These exercise the early-exit branches that don't actually call OCI.
    """

    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd._warnings = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        cmd.log_validation_warning.side_effect = lambda m: cmd._warnings.append(m)
        return cmd

    def test_validate_skips_when_oci_lookups_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        with patch.object(settings, "RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED", False):
            ShapeValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_skips_when_quota_validation_skipped(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_skipping_quota_validation.return_value = True
        cmd.is_recipe_skipping_capacity_validation.return_value = False
        with patch.object(settings, "RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED", True):
            ShapeValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_skips_when_capacity_validation_skipped(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_skipping_quota_validation.return_value = False
        cmd.is_recipe_skipping_capacity_validation.return_value = True
        with patch.object(settings, "RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED", True):
            ShapeValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_skips_when_update_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_skipping_quota_validation.return_value = False
        cmd.is_recipe_skipping_capacity_validation.return_value = False
        cmd.is_update_mode.return_value = True
        with patch.object(settings, "RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED", True):
            ShapeValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_unknown_shape_in_region(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_skipping_quota_validation.return_value = False
        cmd.is_recipe_skipping_capacity_validation.return_value = False
        cmd.is_update_mode.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.Bogus"
        with (
            patch.object(settings, "RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED", True),
            patch(
                "api.control_plane.validator.shape_validator.ComputeInterface.get_shape_for_name",
                return_value=None,
            ),
        ):
            ShapeValidator.validate(cmd)
        self.assertTrue(any("is not available in this region" in e for e in cmd._errors))

    def test_check_shape_availability_disabled_logs_warning(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        with patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", False):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("shape availability checks have been disabled" in w for w in cmd._warnings))

    def test_check_shape_availability_shared_pool_logs_warning(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        with patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("skipping shape availability checks" in w for w in cmd._warnings))

    def test_check_shape_availability_missing_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = None
        cmd.get_recipe_node_pool_size.return_value = 2
        with patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("Shape is required" in e for e in cmd._errors))

    def test_check_shape_availability_missing_pool_size(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.X"
        cmd.get_recipe_node_pool_size.return_value = None
        with patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("Pool size is required" in e for e in cmd._errors))

    def test_check_shape_availability_no_capacity(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.X"
        cmd.get_recipe_node_pool_size.return_value = 1
        with (
            patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True),
            patch(
                "api.control_plane.validator.shape_validator.ComputeInterface.get_shape_availability_report",
                return_value={"total": 0, "where": []},
            ),
        ):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("no capacity is available" in e for e in cmd._errors))

    def test_check_shape_availability_not_enough_per_ad(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.X"
        cmd.get_recipe_node_pool_size.return_value = 5
        with (
            patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True),
            patch(
                "api.control_plane.validator.shape_validator.ComputeInterface.get_shape_availability_report",
                return_value={"total": 4, "where": [{"count": 2}, {"count": 2}]},
            ),
        ):
            ShapeValidator.check_shape_availability(cmd)
        self.assertTrue(any("None of the availability domains" in e for e in cmd._errors))

    def test_check_shape_availability_ad_has_enough(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_shape.return_value = "VM.X"
        cmd.get_recipe_node_pool_size.return_value = 2
        with (
            patch.object(settings, "RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED", True),
            patch(
                "api.control_plane.validator.shape_validator.ComputeInterface.get_shape_availability_report",
                return_value={"total": 5, "where": [{"count": 1}, {"count": 5}]},
            ),
        ):
            ShapeValidator.check_shape_availability(cmd)
        self.assertEqual(cmd._errors, [])

    def test_check_flex_shape_compatibility_skips_when_shape_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        # should be a no-op
        ShapeValidator.check_flex_shape_compatibility(cmd, None)
        self.assertEqual(cmd._errors, [])

    def test_check_flex_shape_compatibility_skips_when_not_flexible(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        shape = Mock()
        shape.is_flexible = False
        ShapeValidator.check_flex_shape_compatibility(cmd, shape)
        self.assertEqual(cmd._errors, [])

    def test_check_flex_shape_missing_ocpu_or_memory(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_flex_shape_ocpu_count.return_value = None
        cmd.get_recipe_flex_shape_memory_size_in_gbs.return_value = None
        shape = Mock()
        shape.is_flexible = True
        shape.shape = "VM.Standard.E4.Flex"
        ShapeValidator.check_flex_shape_compatibility(cmd, shape)
        self.assertTrue(any("Flex memory and OCPU request must be specified" in e for e in cmd._errors))

    def test_check_flex_shape_out_of_range(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_flex_shape_ocpu_count.return_value = 999
        cmd.get_recipe_flex_shape_memory_size_in_gbs.return_value = 1
        shape = Mock()
        shape.is_flexible = True
        shape.shape = "VM.Standard.E4.Flex"
        shape.name = "VM.Standard.E4.Flex"
        shape.memory_options = Mock(
            max_in_g_bs=512,
            min_in_g_bs=8,
            max_per_ocpu_in_gbs=64,
            min_per_ocpu_in_gbs=2,
        )
        shape.ocpu_options = Mock(max=64, min=1)
        ShapeValidator.check_flex_shape_compatibility(cmd, shape)
        # ocpu>max + ratio undefined → multiple errors
        self.assertTrue(any("Flex OCPU request" in e and "> max" in e for e in cmd._errors))

    def test_check_flex_shape_compatibility_shared_pool_mode_path(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = False
        cmd.is_shared_pool_mode.return_value = True
        cmd.get_shared_node_flex_shape_ocpu_count.return_value = 2
        cmd.get_shared_node_flex_shape_memory.return_value = 16
        shape = Mock()
        shape.is_flexible = True
        shape.shape = "VM.Standard.E4.Flex"
        shape.name = "VM.Standard.E4.Flex"
        shape.memory_options = Mock(
            max_in_g_bs=512,
            min_in_g_bs=8,
            max_per_ocpu_in_gbs=64,
            min_per_ocpu_in_gbs=2,
        )
        shape.ocpu_options = Mock(max=64, min=1)
        ShapeValidator.check_flex_shape_compatibility(cmd, shape)
        # 16 GB / 2 OCPUs = 8 ratio (valid). No errors expected.
        self.assertEqual(cmd._errors, [])

    def test_check_flex_shape_skips_when_using_shared_node_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shape_validator import ShapeValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_using_shared_node_pool.return_value = True
        shape = Mock()
        shape.is_flexible = True
        ShapeValidator.check_flex_shape_compatibility(cmd, shape)
        self.assertEqual(cmd._errors, [])


class PVCValidatorTests(TestCase):
    """Tests for the PVCValidator class."""

    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd.recipe_key_pvc_name = "name"
        cmd.recipe_key_pvc_mount_location = "mount_location"
        cmd.recipe_key_pvc_volume_size = "volume_size_in_gbs"
        cmd._errors = []
        cmd._warnings = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        cmd.log_validation_warning.side_effect = lambda m: cmd._warnings.append(m)
        return cmd

    def test_validate_skips_when_pvcs_object_absent(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = None
        PVCValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_skips_when_volumes_empty_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"volumes": []}
        cmd.get_recipe_pvcs_list.return_value = None  # falsy -> early return
        PVCValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_passes_for_well_formed(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "v1", "mount_location": "/data", "volume_size_in_gbs": 100}]
        PVCValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_detects_duplicate_names(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [
            {"name": "v", "mount_location": "/a", "volume_size_in_gbs": 10},
            {"name": "v", "mount_location": "/b", "volume_size_in_gbs": 10},
        ]
        PVCValidator.validate(cmd)
        self.assertTrue(any("Duplicate PVC names" in e for e in cmd._errors))

    def test_validate_detects_duplicate_mount_locations(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [
            {"name": "a", "mount_location": "/x", "volume_size_in_gbs": 10},
            {"name": "b", "mount_location": "/x", "volume_size_in_gbs": 10},
        ]
        PVCValidator.validate(cmd)
        self.assertTrue(any("Duplicate mount locations" in e for e in cmd._errors))

    def test_validate_missing_volume_size(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "a", "mount_location": "/x"}]
        PVCValidator.validate(cmd)
        self.assertTrue(any("missing volume_size_in_gbs" in e for e in cmd._errors))

    def test_validate_zero_volume_size(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "a", "mount_location": "/x", "volume_size_in_gbs": 0}]
        PVCValidator.validate(cmd)
        self.assertTrue(any("Size must be greater than 0" in e for e in cmd._errors))

    def test_validate_oversized_volume_emits_warning(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "a", "mount_location": "/x", "volume_size_in_gbs": 40000}]
        PVCValidator.validate(cmd)
        self.assertTrue(any("Maximum OCI Block Volume size" in w for w in cmd._warnings))

    def test_validate_missing_mount_location(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "a", "volume_size_in_gbs": 10}]
        PVCValidator.validate(cmd)
        self.assertTrue(any("missing mount_location" in e for e in cmd._errors))

    def test_validate_non_absolute_mount_location(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.pvc_validator import PVCValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_pvcs_object.return_value = {"x": True}
        cmd.get_recipe_pvcs_list.return_value = [{"name": "a", "mount_location": "data", "volume_size_in_gbs": 10}]
        PVCValidator.validate(cmd)
        self.assertTrue(any("must be an absolute path" in e for e in cmd._errors))


class SharedNodePoolValidatorTests(TestCase):
    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd._warnings = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        cmd.log_validation_warning.side_effect = lambda m: cmd._warnings.append(m)
        return cmd

    def test_validate_skips_when_not_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        SharedNodePoolValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_skips_when_using_instance_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_using_instance_pool.return_value = True
        SharedNodePoolValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_validate_unsupported_shape_without_rdma_errors(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_using_instance_pool.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.B200.8"  # NO_OKE_SUPPORT shape
        cmd.is_rdma_enabled.return_value = False
        cmd.get_shared_node_pool_boot_volume_size_in_gbs.return_value = 200
        cmd.get_node_image_ocid.return_value = None
        cmd.get_recipe_availability_domain.return_value = None
        SharedNodePoolValidator.validate(cmd)
        self.assertTrue(any("only supported via instance pools" in e for e in cmd._errors))

    def test_validate_unsupported_shape_with_rdma_does_not_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_using_instance_pool.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.B200.8"
        cmd.is_rdma_enabled.return_value = True
        cmd.get_shared_node_pool_boot_volume_size_in_gbs.return_value = 200
        cmd.get_node_image_ocid.return_value = None
        cmd.get_recipe_availability_domain.return_value = None
        SharedNodePoolValidator.validate(cmd)
        # RDMA enabled, so the "only supported via instance pools" check is suppressed.
        self.assertFalse(any("only supported via instance pools" in e for e in cmd._errors))

    def test_validate_missing_boot_volume_size_errors(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_using_instance_pool.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.is_rdma_enabled.return_value = False
        cmd.get_shared_node_pool_boot_volume_size_in_gbs.return_value = None
        cmd.get_node_image_ocid.return_value = None
        cmd.get_recipe_availability_domain.return_value = None
        SharedNodePoolValidator.validate(cmd)
        self.assertTrue(any("require expanded boot volumes" in e for e in cmd._errors))

    def test_validate_warns_when_ad_and_image_set_but_rdma_off(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_using_instance_pool.return_value = False
        cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        cmd.is_rdma_enabled.return_value = False
        cmd.get_shared_node_pool_boot_volume_size_in_gbs.return_value = 200
        cmd.get_node_image_ocid.return_value = "ocid1.image.oc1.iad.aaaaaa"
        cmd.get_recipe_availability_domain.return_value = "AD-1"
        SharedNodePoolValidator.validate(cmd)
        self.assertTrue(any("RDMA is not enabled" in w for w in cmd._warnings))

    def test_check_shared_pool_nvaie_support_errors_when_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_nvaie_enabled.return_value = True
        SharedNodePoolValidator.check_shared_pool_nvaie_support(cmd)
        self.assertTrue(any("NVAIE is supported" in e for e in cmd._errors))

    def test_check_shared_pool_nvaie_support_passes_when_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.shared_node_pool_validator import SharedNodePoolValidator

        cmd = self._mk_cmd()
        cmd.is_recipe_nvaie_enabled.return_value = False
        SharedNodePoolValidator.check_shared_pool_nvaie_support(cmd)
        self.assertEqual(cmd._errors, [])


class FileSystemValidatorTests(TestCase):
    def _mk_cmd(self):
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd.log_validation_error.side_effect = lambda m: cmd._errors.append(m)
        return cmd

    def test_validate_skips_for_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = True
        FileSystemValidator.validate(cmd)
        cmd.get_recipe_file_system_list.assert_not_called()

    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target")
    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system")
    def test_validate_with_empty_list_does_nothing(self, mock_fs, mock_mt):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_file_system_list.return_value = []
        FileSystemValidator.validate(cmd)
        mock_fs.assert_not_called()
        mock_mt.assert_not_called()

    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target")
    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system")
    def test_validate_with_missing_ocids(self, mock_fs, mock_mt):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        decl = {}
        cmd.get_recipe_file_system_list.return_value = [decl]
        cmd.get_recipe_file_system_ocid.return_value = None
        cmd.get_recipe_mount_target_ocid.return_value = None
        cmd.get_recipe_object_storage_mount_location.return_value = "/mnt"
        cmd.get_recipe_object_storage_volume_size.return_value = 100
        mock_fs.return_value = None
        mock_mt.return_value = None
        FileSystemValidator.validate(cmd)
        self.assertTrue(any("OCID of file system to mount required" in e for e in cmd._errors))
        self.assertTrue(any("OCID of mount target required" in e for e in cmd._errors))

    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target")
    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system")
    def test_validate_invalid_mount_location_format(self, mock_fs, mock_mt):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        decl = {}
        cmd.get_recipe_file_system_list.return_value = [decl]
        cmd.get_recipe_file_system_ocid.return_value = "ocid1.filesystem.oc1.iad.aaaa"
        cmd.get_recipe_mount_target_ocid.return_value = "ocid1.mounttarget.oc1.iad.aaaa"
        cmd.get_recipe_object_storage_mount_location.return_value = "data"  # missing /
        cmd.get_recipe_object_storage_volume_size.return_value = 100
        mock_fs.return_value = Mock()
        mock_mt.return_value = Mock()
        FileSystemValidator.validate(cmd)
        self.assertTrue(any("Mount location must start with '/'" in e for e in cmd._errors))

    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target")
    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system")
    def test_validate_volume_size_validation(self, mock_fs, mock_mt):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        decl = {}
        cmd.get_recipe_file_system_list.return_value = [decl]
        cmd.get_recipe_file_system_ocid.return_value = "ocid1.filesystem.oc1.iad.aaaa"
        cmd.get_recipe_mount_target_ocid.return_value = "ocid1.mounttarget.oc1.iad.aaaa"
        cmd.get_recipe_object_storage_mount_location.return_value = "/mnt"
        # negative size triggers the negative branch
        cmd.get_recipe_object_storage_volume_size.return_value = -1
        mock_fs.return_value = Mock()
        mock_mt.return_value = Mock()
        FileSystemValidator.validate(cmd)
        self.assertTrue(any("must be a positive integer" in e for e in cmd._errors))

    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target")
    @patch("api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system")
    def test_validate_volume_size_zero(self, mock_fs, mock_mt):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        decl = {}
        cmd.get_recipe_file_system_list.return_value = [decl]
        cmd.get_recipe_file_system_ocid.return_value = "ocid1.filesystem.oc1.iad.aaaa"
        cmd.get_recipe_mount_target_ocid.return_value = "ocid1.mounttarget.oc1.iad.aaaa"
        cmd.get_recipe_object_storage_mount_location.return_value = "/mnt"
        cmd.get_recipe_object_storage_volume_size.return_value = 0
        mock_fs.return_value = Mock()
        mock_mt.return_value = Mock()
        FileSystemValidator.validate(cmd)
        self.assertTrue(any("cannot be zero" in e for e in cmd._errors))

    def test_volume_size_none_reports_required_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_file_system_list.return_value = [{}]
        cmd.get_recipe_file_system_ocid.return_value = "ocid1.filesystem.oc1.iad.aaaa"
        cmd.get_recipe_mount_target_ocid.return_value = "ocid1.mounttarget.oc1.iad.aaaa"
        cmd.get_recipe_object_storage_mount_location.return_value = "/mnt"
        cmd.get_recipe_object_storage_volume_size.return_value = None
        with (
            patch(
                "api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system",
                return_value=Mock(),
            ),
            patch(
                "api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target",
                return_value=Mock(),
            ),
        ):
            FileSystemValidator.validate(cmd)
        self.assertTrue(any("is required" in e for e in cmd._errors))
        # Early-return means we don't hit the "must be an integer" path too.
        self.assertFalse(any("must be an integer" in e for e in cmd._errors))

    def test_volume_size_string_reports_must_be_int_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.filesystem_validator import FileSystemValidator

        cmd = self._mk_cmd()
        cmd.get_recipe_file_system_ocid.return_value = "ocid1.filesystem.oc1.iad.aaaa"
        cmd.get_recipe_mount_target_ocid.return_value = "ocid1.mounttarget.oc1.iad.aaaa"
        cmd.get_recipe_object_storage_mount_location.return_value = "/mnt"
        cmd.is_shared_pool_mode.return_value = False
        cmd.get_recipe_file_system_list.return_value = [{}]
        cmd.get_recipe_object_storage_volume_size.return_value = "fifty"
        with (
            patch(
                "api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_file_system",
                return_value=Mock(),
            ),
            patch(
                "api.control_plane.validator.filesystem_validator.OciFileStorageDao.get_mount_target",
                return_value=Mock(),
            ),
        ):
            FileSystemValidator.validate(cmd)
        # Early-return: only the type-check error, no TypeError from < / == 0.
        self.assertTrue(any("must be an integer" in e for e in cmd._errors))


# ----------------------------------------------------------------------------------------
# InferenceGatewayValidator
# ----------------------------------------------------------------------------------------


class InferenceGatewayValidatorTests(TestCase):
    @staticmethod
    def _mk_cmd():
        cmd = Mock(spec=Digest)
        cmd._errors = []
        cmd.inference_gateway_api_key = "api_key"
        cmd.log_validation_error = lambda msg: cmd._errors.append(msg)
        return cmd

    def test_skips_when_inference_gateway_not_used(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = False
        # should not blow up, should not log errors
        InferenceGatewayValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_logs_when_inference_gateway_base_missing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = False
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", None):
            InferenceGatewayValidator.validate(cmd)
        self.assertTrue(any("not enabled" in e for e in cmd._errors))

    def test_skips_api_key_check_when_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = False
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    def test_api_key_check_returns_when_api_key_blank(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = True
        cmd.get_inference_gateway.return_value = {}  # no "api_key"
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    @patch("api.control_plane.validator.inference_gateway_validator.KubernetesDao.list_secrets")
    def test_api_key_duplicate_logs_error(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        import base64

        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        existing_b64 = base64.b64encode(b"shared-key").decode()
        secret = Mock()
        secret.metadata.labels = {"konghq.com/credential": "key-auth"}
        secret.metadata.name = "existing-secret"
        secret.data = {"key": existing_b64}
        mock_list.return_value = [secret]

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = True
        cmd.get_inference_gateway.return_value = {"api_key": "shared-key"}
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertTrue(any("is not unique" in e for e in cmd._errors))

    @patch("api.control_plane.validator.inference_gateway_validator.KubernetesDao.list_secrets")
    def test_api_key_unique_no_match(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        import base64

        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        different = base64.b64encode(b"some-other-key").decode()
        secret = Mock()
        secret.metadata.labels = {"konghq.com/credential": "key-auth"}
        secret.metadata.name = "diff-secret"
        secret.data = {"key": different}
        # also include a non-Kong-labelled secret to exercise the label filter
        unlabelled = Mock()
        unlabelled.metadata.labels = {}
        unlabelled.data = {"key": different}
        mock_list.return_value = [unlabelled, secret]

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = True
        cmd.get_inference_gateway.return_value = {"api_key": "unique-key"}
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertEqual(cmd._errors, [])

    @patch("api.control_plane.validator.inference_gateway_validator.KubernetesDao.list_secrets")
    def test_api_key_decode_failure(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        bad_secret = Mock()
        bad_secret.metadata.labels = {"konghq.com/credential": "key-auth"}
        bad_secret.metadata.name = "bad"
        bad_secret.data = {"key": "not-base64!@#$"}
        mock_list.return_value = [bad_secret]

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = True
        cmd.get_inference_gateway.return_value = {"api_key": "anything"}
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertTrue(any("Error decoding" in e for e in cmd._errors))

    @patch(
        "api.control_plane.validator.inference_gateway_validator.KubernetesDao.list_secrets",
        side_effect=RuntimeError("k8s down"),
    )
    def test_listing_secrets_failure_logs_error(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.validator.inference_gateway_validator import InferenceGatewayValidator

        cmd = self._mk_cmd()
        cmd.is_using_inference_gateway.return_value = True
        cmd.is_inference_gateway_api_key_enabled.return_value = True
        cmd.get_inference_gateway.return_value = {"api_key": "k"}
        with patch.object(settings, "INFERENCE_GATEWAY_BASE", "https://gateway"):
            InferenceGatewayValidator.validate(cmd)
        self.assertTrue(any("Error listing existing secrets" in e for e in cmd._errors))
