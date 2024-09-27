import logging
from unittest import skip
from django.test import TestCase
from jsonschema import exceptions
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil

logger = logging.getLogger("test")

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

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:
            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            # logging.info(f'validating {filename}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)


    def test_example_workspace_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "workspace_examples/")

        for filename in filenames:
            instance = JsonUtil.get_json_schema_example_file_contents(filename, "workspace_examples/")
            # logging.info(f'validating {filename}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)


    def test_example_shared_pool_validity(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        subdir = "shared_node_pool_examples/"
        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + subdir)

        for filename in filenames:
            instance = JsonUtil.get_json_schema_example_file_contents(filename, subdir)
            # logging.info(f'validating {filename}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)