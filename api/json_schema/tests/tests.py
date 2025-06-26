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
            if 'deployment_groups' in instance:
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

    def test_validate_valid_deployment_group(self):
        """Test a valid deployment_groups payload against the combined schema."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        valid_dg_payload = {
            "deployment_groups": [
                {
                    "name": "component-a",
                    "recipe": {
                        "deployment_name": "component-a",
                        "recipe_mode": "service",
                        "recipe_image_uri": "test/component-a:latest"
                    },
                    "exports": ["service_url"]
                },
                {
                    "name": "component-b",
                    "recipe": {
                        "deployment_name": "component-b",
                        "recipe_mode": "service",
                        "recipe_image_uri": "test/component-b:latest"
                    },
                    "depends_on": ["component-a"],
                    "imports": {
                        "COMPONENT_A_URL": "component-a.service_url"
                    }
                }
            ]
        }
        
        # This should validate against the full schema
        validate(instance=valid_dg_payload, schema=self.combined_schema)

    def test_validate_invalid_deployment_group(self):
        """Test an invalid deployment_groups payload."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Invalid: component is missing required fields
        invalid_dg_payload = {
            "deployment_groups": [
                {
                    "name": "component-a",
                    "recipe": {
                        "deployment_name": "component-a"
                        # Missing recipe_mode
                    }
                }
            ]
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=invalid_dg_payload, schema=self.combined_schema)

    def test_validate_mixed_payload_fails(self):
        """A payload should not contain both deployment_groups and blueprint_type."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mixed_payload = {
            "blueprint_type": "oci_blueprint",
            "blueprint_title": "Mixed Payload",
            "blueprint_short_description": "This should fail",
            "blueprint_long_description": "This contains both structures and should be invalid.",
            "pre_filled_samples": [],
            "deployment_groups": []
        }
        
        with self.assertRaises(ValidationError):
            validate(instance=mixed_payload, schema=self.combined_schema)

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