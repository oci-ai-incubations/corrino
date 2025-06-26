import logging
from django.test import TestCase

from api.control_plane.digest import Digest
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("manifest")

# @skip('skip / ManifestTest')
class ManifestTest(TestCase):

    def _is_deployment_groups_file(self, instance):
        """Check if the instance uses deployment_groups format."""
        return "deployment_groups" in instance

    def _get_single_recipe_files(self, directory):
        """Get all JSON files that are single recipes (not deployment groups)."""
        all_filenames = FileUtil.list_files_in_directory(directory, include_full_path=True)
        single_recipe_files = []
        
        for filename in all_filenames:
            if filename.endswith('.json'):
                try:
                    instance = JsonUtil.load_from_file(filename)
                    if not self._is_deployment_groups_file(instance):
                        single_recipe_files.append(filename)
                except Exception:
                    # Skip files that can't be loaded
                    continue
                    
        return single_recipe_files

    # @skip('skip / ManifestTest')
    def test_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            logging.info(yaml_manifest)


    # @skip('skip / ManifestTest')
    def test_job_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_job_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

    def test_cleanup_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "cleanup_job_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_ingress_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_ingress_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_db23ai_free_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "addon_db23ai_free_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    # @skip('skip / ManifestTest')
    def test_shared_pool_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "shared_node_pool_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)
