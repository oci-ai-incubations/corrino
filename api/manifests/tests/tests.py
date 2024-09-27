import logging
from django.test import TestCase

from api.control_plane.digest import Digest
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("test")

# @skip('skip / ManifestTest')
class ManifestTest(TestCase):

    # @skip('skip / ManifestTest')
    def test_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

    # @skip('skip / ManifestTest')
    def test_job_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_job_template.yaml"

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

    def test_cleanup_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "cleanup_job_template.yaml"

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_ingress_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_ingress_template.yaml"

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_db23ai_free_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "addon_db23ai_free_template.yaml"

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "payload_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    # @skip('skip / ManifestTest')
    def test_shared_pool_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "shared_pool_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.get_json_schema_example_file_contents(filename, "shared_pool_examples/")
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            cmd.accept_contract_recipe(instance)
            recipe = cmd.get_recipe()
            internals = cmd.get_internals()
            identifiers =  cmd.get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

