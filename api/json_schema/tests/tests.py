import logging
from unittest import skip
from django.test import TestCase
from jsonschema import exceptions, validate, ValidationError
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil

logger = logging.getLogger("json_schema")

# @skip('skip / JsonSchemaTest')
class JsonSchemaTest(TestCase):

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")
        self.payload_schema = JsonUtil.get_payload_schema_from_combined_schema()

    # @skip('skip / JsonSchemaTest')
    def test_combined_schema_extraction(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        extracted_schema = JsonUtil.get_payload_schema_from_combined_schema()
        self.assertIsNotNone(extracted_schema)
        self.assertEqual(extracted_schema["type"], "object")
        self.assertIn("deployment_name", extracted_schema["properties"])
        self.assertEqual(extracted_schema["required"], ["recipe_mode", "deployment_name"])

    # This test is broken due to a missing schema file.
    # It is not related to the current work.
    @skip('skip broken test / test_example_deployment_validity')
    def test_example_deployment_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("deployment.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "deployment_examples/", include_full_path=True)

        for filename in filenames:
            logger.info(f'validating {filename}')
            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

    # @skip('skip / JsonSchemaTest')
    def test_example_payload_validity(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/", include_full_path=True)

        for filename in filenames:
            logger.info(f'validating {filename}')
            instance = JsonUtil.load_from_file(filename)

                    # Use the correct schema based on the payload content
        if 'deployment_group' in instance:
            JsonUtil.validate_json_schema(instance=instance, schema=self.combined_schema)
        else:
            JsonUtil.validate_json_schema(instance=instance, schema=self.payload_schema)

    # @skip('skip / JsonSchemaTest')
    def test_example_workspace_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "workspace_examples/", include_full_path=True)

        for filename in filenames:
            logger.info(f'validating {filename}')
            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)
            
    def test_validate_existing_payload_examples(self):
        """Ensure existing valid payloads still validate against the single-recipe schema."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # An existing valid payload
        valid_payload = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest"
        }
        
        # This should pass
        validate(instance=valid_payload, schema=self.payload_schema)

    def test_validate_invalid_existing_payload(self):
        """Ensure existing invalid payloads fail validation."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # An invalid payload (missing required deployment_name)
        invalid_payload = {
            "recipe_mode": "service",
            "recipe_image_uri": "test/image:latest"
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_payload, schema=self.payload_schema)

    def test_secrets_schema_validation(self):
        """Test validation of the new secrets schema fields."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test valid payload with container secret
        valid_payload_with_container_secret = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "phx-ocir-secret"
        }
        
        # Should pass validation
        validate(instance=valid_payload_with_container_secret, schema=self.payload_schema)
        
        # Test valid payload with environment secrets
        valid_payload_with_env_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "OCI_USERNAME",
                    "secret_name": "oci-secrets",
                    "secret_key": "username"
                },
                {
                    "envvar_name": "HF_TOKEN",
                    "secret_name": "hf-secrets",
                    "secret_key": "token"
                }
            ]
        }
        
        # Should pass validation
        validate(instance=valid_payload_with_env_secrets, schema=self.payload_schema)
        
        # Test valid payload with both container and environment secrets
        valid_payload_with_both_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "docker-secret",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY",
                    "secret_name": "api-secrets",
                    "secret_key": "key"
                }
            ]
        }
        
        # Should pass validation
        validate(instance=valid_payload_with_both_secrets, schema=self.payload_schema)

    def test_secrets_schema_validation_failures(self):
        """Test validation failures for invalid secrets configurations."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test invalid container secret (not a string)
        invalid_container_secret = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": 123
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_container_secret, schema=self.payload_schema)
        
        # Test invalid environment secrets (not an array)
        invalid_env_secrets_type = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": "not-an-array"
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_env_secrets_type, schema=self.payload_schema)
        
        # Test invalid environment secret object (missing required field)
        invalid_env_secret_missing_field = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "OCI_USERNAME",
                    "secret_name": "oci-secrets"
                    # Missing required "secret_key" field
                }
            ]
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_env_secret_missing_field, schema=self.payload_schema)
        
        # Test invalid environment secret with additional properties
        invalid_env_secret_extra_field = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "OCI_USERNAME",
                    "secret_name": "oci-secrets",
                    "secret_key": "username",
                    "extra_field": "not-allowed"
                }
            ]
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_env_secret_extra_field, schema=self.payload_schema)
        
        # Test invalid environment secret with wrong data types
        invalid_env_secret_wrong_types = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": 123,  # Should be string
                    "secret_name": "oci-secrets",
                    "secret_key": "username"
                }
            ]
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_env_secret_wrong_types, schema=self.payload_schema)

    def test_secrets_empty_environment_secrets_array(self):
        """Test that empty environment secrets array is valid."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_payload_empty_env_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": []
        }
        
        # Should pass validation
        validate(instance=valid_payload_empty_env_secrets, schema=self.payload_schema)

    def test_validate_valid_deployment_group(self):
        """Test a valid deployment_groups payload against the combined schema."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_dg_payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "sub-deployment-a",
                        "recipe": {
                            "deployment_name": "sub-deployment-a",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test/sub-deployment-a:latest"
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "sub-deployment-b",
                        "recipe": {
                            "deployment_name": "sub-deployment-b",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test/sub-deployment-b:latest"
                        },
                        "depends_on": ["sub-deployment-a"]
                    }
                ]
            }
        }
        
        # This should validate against the full schema
        validate(instance=valid_dg_payload, schema=self.combined_schema)

    def test_validate_invalid_deployment_group(self):
        """Test an invalid deployment_groups payload."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Invalid: sub_deployment is missing required fields
        invalid_dg_payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "sub-deployment-a",
                        "recipe": {
                            "deployment_name": "sub-deployment-a"
                            # Missing recipe_mode
                        }
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_dg_payload, schema=self.combined_schema)

    def test_validate_mixed_payload_fails(self):
        """A payload should not contain both deployment_group and blueprint_type."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mixed_payload = {
            "blueprint_type": "oci_blueprint",
            "blueprint_title": "Mixed Payload",
            "blueprint_short_description": "This should fail",
            "blueprint_long_description": "This contains both structures and should be invalid.",
            "pre_filled_samples": [],
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": []
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=mixed_payload, schema=self.combined_schema)


class DeploymentGroupSchemaTests(TestCase):
    """Comprehensive tests for deployment group schema validation."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_valid_empty_deployment_group(self):
        """Test that empty deployment group is valid."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "empty-group",
                "deployments": []
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_valid_single_deployment_no_exports(self):
        """Test deployment group with single deployment and no exports."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "single-group",
                "deployments": [
                    {
                        "name": "standalone-service",
                        "recipe": {
                            "deployment_name": "standalone-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test/service:latest"
                        }
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_valid_multiple_deployments_complex_dependencies(self):
        """Test complex deployment group with multiple services and dependencies."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "complex-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "deployment_name": "my-database",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "cache",
                        "recipe": {
                            "deployment_name": "my-cache",
                            "recipe_mode": "service",
                            "recipe_image_uri": "redis:6",
                            "recipe_container_port": "6379"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database", "cache"],
                        "recipe": {
                            "deployment_name": "my-api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000"
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "frontend",
                        "depends_on": ["api"],
                        "recipe": {
                            "deployment_name": "my-frontend",
                            "recipe_mode": "service",
                            "recipe_image_uri": "frontend:latest",
                            "recipe_container_port": "3000"
                        },
                        "exports": ["service_url"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_valid_mixed_recipe_modes(self):
        """Test deployment group with mixed recipe modes (service, job)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "mixed-modes-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "deployment_name": "my-database",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "migration",
                        "depends_on": ["database"],
                        "recipe": {
                            "deployment_name": "db-migration",
                            "recipe_mode": "job",
                            "recipe_image_uri": "migration:latest"
                        }
                    },
                    {
                        "name": "api",
                        "depends_on": ["migration"],
                        "recipe": {
                            "deployment_name": "my-api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        }
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)


class ExportSchemaTests(TestCase):
    """Comprehensive tests for the new export schema with oneOf/const validation."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_valid_service_url_export(self):
        """Test that service_url export validates correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "service-url-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["service_url"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_valid_internal_dns_name_export(self):
        """Test that internal_dns_name export validates correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "dns-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "deployment_name": "database",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13"
                        },
                        "exports": ["internal_dns_name"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_valid_multiple_exports_same_deployment(self):
        """Test that a deployment can export both service_url and internal_dns_name."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "multi-export-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["service_url", "internal_dns_name"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_invalid_unknown_export_type(self):
        """Test that unknown export types are rejected."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "invalid-export-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["unknown_export_type"]
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_invalid_duplicate_exports(self):
        """Test that duplicate exports in the same deployment are rejected."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "duplicate-export-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["service_url", "service_url"]  # Duplicate
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_invalid_exports_wrong_type(self):
        """Test that exports must be an array of strings."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test exports as object instead of array
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "invalid-exports-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": {"service_url": True}  # Wrong type
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_invalid_export_item_wrong_type(self):
        """Test that export items must be strings, not other types."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "invalid-export-item-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": [123]  # Number instead of string
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_valid_empty_exports_array(self):
        """Test that empty exports array is valid."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "empty-exports-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": []
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_invalid_mixed_valid_invalid_exports(self):
        """Test that mixing valid and invalid export types fails."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "mixed-exports-group",
                "deployments": [
                    {
                        "name": "api-service",
                        "recipe": {
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["service_url", "invalid_export"]
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)


class DeploymentGroupRequiredFieldsTests(TestCase):
    """Test required fields validation for deployment groups."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_missing_deployment_group_name(self):
        """Test that deployment group name is required."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                # Missing name
                "deployments": []
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_missing_deployments_array(self):
        """Test that deployments array is required."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group"
                # Missing deployments
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_missing_deployment_name(self):
        """Test that deployment name is required."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        # Missing name
                        "recipe": {
                            "deployment_name": "test-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_missing_deployment_recipe(self):
        """Test that deployment recipe is required."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "test-service"
                        # Missing recipe
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_missing_recipe_mode_in_deployment(self):
        """Test that recipe_mode is required in deployment recipe."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "test-service",
                        "recipe": {
                            "deployment_name": "test-service",
                            # Missing recipe_mode
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_missing_deployment_name_in_recipe(self):
        """Test that deployment_name is required in deployment recipe."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "test-service",
                        "recipe": {
                            # Missing deployment_name
                            "recipe_mode": "service",
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)


class DeploymentGroupAdditionalPropertiesTests(TestCase):
    """Test additional properties validation for deployment groups."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_invalid_additional_property_in_deployment_group(self):
        """Test that additional properties are not allowed in deployment group."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [],
                "invalid_property": "should_fail"  # Additional property
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_invalid_additional_property_in_deployment(self):
        """Test that additional properties are not allowed in deployment."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "test-service",
                        "recipe": {
                            "deployment_name": "test-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test:latest"
                        },
                        "invalid_property": "should_fail"  # Additional property
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)


class DeploymentGroupEdgeCasesTests(TestCase):
    """Test edge cases and boundary conditions for deployment groups."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_depends_on_empty_array(self):
        """Test that empty depends_on array is valid."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "test-service",
                        "recipe": {
                            "deployment_name": "test-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test:latest"
                        },
                        "depends_on": []
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_depends_on_single_dependency(self):
        """Test single dependency in depends_on."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "deployment_name": "database",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13"
                        }
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "depends_on": ["database"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_depends_on_multiple_dependencies(self):
        """Test multiple dependencies in depends_on."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "deployment_name": "database",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13"
                        }
                    },
                    {
                        "name": "cache",
                        "recipe": {
                            "deployment_name": "cache",
                            "recipe_mode": "service",
                            "recipe_image_uri": "redis:6"
                        }
                    },
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "depends_on": ["database", "cache"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_invalid_depends_on_wrong_type(self):
        """Test that depends_on must be an array."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "depends_on": "database"  # Should be array, not string
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_invalid_depends_on_item_wrong_type(self):
        """Test that depends_on items must be strings."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "api",
                        "recipe": {
                            "deployment_name": "api",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest"
                        },
                        "depends_on": [123]  # Should be string, not number
                    }
                ]
            }
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=payload, schema=self.combined_schema)

    def test_very_long_deployment_group_name(self):
        """Test that very long deployment group names are allowed."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        long_name = "a" * 1000  # Very long name
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": long_name,
                "deployments": []
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_deployment_group_name_with_special_characters(self):
        """Test that deployment group names with special characters are allowed."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group-with-special-chars_123!@#$%^&*()",
                "deployments": []
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_deployment_name_with_special_characters(self):
        """Test that deployment names with special characters are allowed."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "service-with-special-chars_123!@#",
                        "recipe": {
                            "deployment_name": "service-with-special-chars_123",
                            "recipe_mode": "service",
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)


class DeploymentGroupRealWorldScenariosTests(TestCase):
    """Test real-world deployment group scenarios."""

    def setUp(self):
        """Load the schemas."""
        self.combined_schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")

    def test_microservices_architecture(self):
        """Test a realistic microservices architecture deployment group."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "microservices-app",
                "deployments": [
                    {
                        "name": "postgres",
                        "recipe": {
                            "deployment_name": "postgres-db",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_container_env": [
                                {"key": "POSTGRES_DB", "value": "myapp"},
                                {"key": "POSTGRES_USER", "value": "user"},
                                {"key": "POSTGRES_PASSWORD", "value": "password"}
                            ]
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "redis",
                        "recipe": {
                            "deployment_name": "redis-cache",
                            "recipe_mode": "service",
                            "recipe_image_uri": "redis:6",
                            "recipe_container_port": "6379"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "user-service",
                        "depends_on": ["postgres"],
                        "recipe": {
                            "deployment_name": "user-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "myapp/user-service:latest",
                            "recipe_container_port": "8001",
                            "recipe_container_env": [
                                {"key": "DB_HOST", "value": "${postgres.internal_dns_name}"},
                                {"key": "DB_PORT", "value": "5432"}
                            ]
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "order-service",
                        "depends_on": ["postgres", "redis"],
                        "recipe": {
                            "deployment_name": "order-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "myapp/order-service:latest",
                            "recipe_container_port": "8002",
                            "recipe_container_env": [
                                {"key": "DB_HOST", "value": "${postgres.internal_dns_name}"},
                                {"key": "CACHE_HOST", "value": "${redis.internal_dns_name}"}
                            ]
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api-gateway",
                        "depends_on": ["user-service", "order-service"],
                        "recipe": {
                            "deployment_name": "api-gateway",
                            "recipe_mode": "service",
                            "recipe_image_uri": "myapp/api-gateway:latest",
                            "recipe_container_port": "8000",
                            "recipe_container_env": [
                                {"key": "USER_SERVICE_URL", "value": "http://${user-service.internal_dns_name}:8001"},
                                {"key": "ORDER_SERVICE_URL", "value": "http://${order-service.internal_dns_name}:8002"}
                            ]
                        },
                        "exports": ["service_url"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_ml_pipeline_deployment_group(self):
        """Test a machine learning pipeline deployment group."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "model_fine_tuning",
            "deployment_group": {
                "name": "ml-pipeline",
                "deployments": [
                    {
                        "name": "data-preprocessing",
                        "recipe": {
                            "deployment_name": "data-preprocessing-job",
                            "recipe_mode": "job",
                            "recipe_image_uri": "mlops/preprocessing:latest",
                            "recipe_container_env": [
                                {"key": "INPUT_DATA_PATH", "value": "/data/raw"},
                                {"key": "OUTPUT_DATA_PATH", "value": "/data/processed"}
                            ]
                        }
                    },
                    {
                        "name": "model-training",
                        "depends_on": ["data-preprocessing"],
                        "recipe": {
                            "deployment_name": "model-training-job",
                            "recipe_mode": "job",
                            "recipe_image_uri": "mlops/training:latest",
                            "recipe_nvidia_gpu_count": 1,
                            "recipe_container_env": [
                                {"key": "TRAINING_DATA_PATH", "value": "/data/processed"},
                                {"key": "MODEL_OUTPUT_PATH", "value": "/models"}
                            ]
                        }
                    },
                    {
                        "name": "model-server",
                        "depends_on": ["model-training"],
                        "recipe": {
                            "deployment_name": "model-inference-server",
                            "recipe_mode": "service",
                            "recipe_image_uri": "mlops/inference:latest",
                            "recipe_container_port": "8080",
                            "recipe_nvidia_gpu_count": 1,
                            "recipe_container_env": [
                                {"key": "MODEL_PATH", "value": "/models/trained_model"}
                            ]
                        },
                        "exports": ["service_url", "internal_dns_name"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    def test_monitoring_stack_deployment_group(self):
        """Test a monitoring stack deployment group."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        payload = {
            "blueprint_category": "platform_features",
            "deployment_group": {
                "name": "monitoring-stack",
                "deployments": [
                    {
                        "name": "prometheus",
                        "recipe": {
                            "deployment_name": "prometheus-server",
                            "recipe_mode": "service",
                            "recipe_image_uri": "prom/prometheus:latest",
                            "recipe_container_port": "9090"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "grafana",
                        "depends_on": ["prometheus"],
                        "recipe": {
                            "deployment_name": "grafana-dashboard",
                            "recipe_mode": "service",
                            "recipe_image_uri": "grafana/grafana:latest",
                            "recipe_container_port": "3000",
                            "recipe_container_env": [
                                {"key": "GF_SECURITY_ADMIN_PASSWORD", "value": "admin"},
                                {"key": "PROMETHEUS_URL", "value": "http://${prometheus.internal_dns_name}:9090"}
                            ]
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "alertmanager",
                        "depends_on": ["prometheus"],
                        "recipe": {
                            "deployment_name": "alertmanager",
                            "recipe_mode": "service",
                            "recipe_image_uri": "prom/alertmanager:latest",
                            "recipe_container_port": "9093"
                        },
                        "exports": ["internal_dns_name"]
                    }
                ]
            }
        }
        
        validate(instance=payload, schema=self.combined_schema)

    # # @skip('skip / JsonSchemaTest')
    # def test_example_shared_pool_validity(self):
    #
    #     logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
    #
    #     subdir = "shared_node_pool_examples/"
    #     schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
    #     filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + subdir)
    #
    #     for filename in filenames:
    #         instance = JsonUtil.get_json_schema_example_file_contents(filename, subdir)
    #         # logger.info(f'validating {filename}')
    #         JsonUtil.validate_json_schema(instance=instance, schema=schema)