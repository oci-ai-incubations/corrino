import logging
from unittest import skip
from django.test import TestCase
from jsonschema import exceptions

from api.cmd import CorrinoCmd
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("test")

# @skip('skip / ManifestTest')
class ManifestTest(TestCase):


    # def test_manifest_rendering(self):
    #     logger.info(self._testMethodName)
    #
    #     schema = JsonUtil.get_json_schema_file_contents("deployment.schema.json")
    #     instance = JsonUtil.get_json_schema_example_file_contents("deployment.example.json", "deployment_examples/")
    #     JsonUtil.validate_json_schema(instance=instance, schema=schema)
    #

    def test_manifest_rendering(self):
        logger.info(self._testMethodName)

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:
            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")

            logging.info(f'validating {filename}')
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = CorrinoCmd()
            cmd.accept_contract_recipe(instance['recipe'])
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals)
            logging.info(yaml_manifest)

