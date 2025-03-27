import logging
from unittest import skip
from django.test import TestCase
from jsonschema import exceptions
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil

logger = logging.getLogger("json_schema")

# @skip('skip / JsonSchemaTest')
class JsonSchemaTest(TestCase):

    # @skip('skip / JsonSchemaTest')
    def test_example_deployment_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("deployment.schema.json")
        instance = JsonUtil.get_json_schema_example_file_contents("deployment.example.json", "deployment_examples/")
        JsonUtil.validate_json_schema(instance=instance, schema=schema)

    # @skip('skip / JsonSchemaTest')
    def test_example_payload_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filepaths = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples", include_full_path=True)

        for filepath in filepaths:
            instance = JsonUtil.load_from_file(filepath)
            logger.info(f'validating {filepath}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

    # @skip('skip / JsonSchemaTest')
    def test_example_workspace_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        filepaths = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "workspace_examples", include_full_path=True)

        for filepath in filepaths:
            instance = JsonUtil.load_from_file(filepath)
            logger.info(f'validating {filepath}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)
            
    def test_combined_schema_extraction(self):
        """Test that the payload schema extracted from combined schema works correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Get the extracted payload schema
        extracted_schema = JsonUtil.get_payload_schema_from_combined_schema()
        
        # Get a sample payload
        filepaths = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples", include_full_path=True)
        if filepaths:
            sample_instance = JsonUtil.load_from_file(filepaths[0])
            
            # Validate the sample instance against the extracted schema
            JsonUtil.validate_json_schema(instance=sample_instance, schema=extracted_schema)
            
            # Also verify the schema has required fields
            self.assertIn("properties", extracted_schema)
            self.assertIn("recipe_mode", extracted_schema["properties"])
            self.assertIn("deployment_name", extracted_schema["properties"])
            self.assertEqual(extracted_schema["required"], ["recipe_mode", "deployment_name"])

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