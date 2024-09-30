import logging
from unittest import skip
from django.test import TestCase

import api
from api.control_plane.digest import Digest
from api.control_plane.validator import RecipeValidator
from api.exceptions import RecipeError
from project import settings
from utils import JsonUtil
from utils.utils_file import FileUtil

logger = logging.getLogger("test")


# @skip('skip / DigestTests')
class DigestTests(TestCase):
    """
    """

    def test_canonical_name_generation(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()

        digest.set_canonical_name('HELLO this is a test')
        self.assertEqual('hello-this-is-a-test', digest.get_canonical_name())

        digest.set_canonical_name('--doing something     ')
        self.assertEqual('doing-something', digest.get_canonical_name())

        #  test max length
        digest.set_canonical_name('123456789012345678901234567890')
        self.assertEqual(Digest.canonical_name_max_length, len(digest.get_canonical_name()))

        digest.set_canonical_name('!@#$%^&*() doing something  -[]{}')
        self.assertEqual('doing-something', digest.get_canonical_name())

        digest.set_canonical_name('Recipe A-1.3')
        self.assertEqual('recipe-a13', digest.get_canonical_name())


    def test_property_archival(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        digest.add_data('foo', 12345)
        digest.add_data('bar', "ok")
        digest.add_data('baz', {"this": "works"})

        digest.archive_property('baz')
        archives = digest.get_archived_properties()
        self.assertEqual(archives, [{"baz":{"this": "works"}}])
        self.assertIsNone(digest.get_data('baz'))


# @skip('skip / RecipeValidatorTests')
class RecipeValidatorTests(TestCase):

    def test_valid_recipe(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        filenames = FileUtil.list_files_in_directory(settings.CP_JSON_SCHEMA_DIR + "payload_examples/",
                                                     include_full_path=True)

        for filename in filenames:
            validator = RecipeValidator(JsonUtil.load_from_file(filename))
            self.assertTrue(validator.validate(throw_exception=False).is_valid())

    @skip('skip / test_invalid_recipe_missing_ephemeral')
    def test_invalid_recipe_missing_ephemeral(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 1,
            # "recipe_ephemeral_storage_size": 30
        }

        validator = RecipeValidator(recipe)
        self.assertFalse(validator.validate(throw_exception=False).is_valid())


    @skip('skip / test_invalid_recipe_wrong_architecture')
    def test_invalid_recipe_wrong_architecture(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 1,
            "recipe_ephemeral_storage_size": 30,
            "recipe_node_selector_arch": "arm64",  # this is incorrect
        }

        validator = RecipeValidator(recipe)
        self.assertFalse(validator.validate(throw_exception=False).is_valid())


    @skip('skip / test_invalid_recipe_missing_arm64_architecture')
    def test_invalid_recipe_missing_arm64_architecture(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Ampere 2 OCPUs",
            "recipe_image_uri": "ghcr.io/amperecomputingai/llama.cpp:1.2.0",
            "recipe_container_port": "8084",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard.A1.Flex",
            "recipe_node_pool_size": 1,
            # "recipe_node_selector_arch": "arm64", this is missing, validator will add it and generate a warning
            "recipe_node_boot_volume_size_in_gbs": 200,
            "recipe_flex_shape_ocpu_count": 2,
            "recipe_flex_shape_memory_size_in_gbs": 100
        }

        validator = RecipeValidator(recipe)
        self.assertFalse(validator.validate(throw_exception=False).is_valid())


    @skip('skip / test_invalid_recipe_missing_gpu_count')
    def test_invalid_recipe_missing_gpu_count(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            # "recipe_nvidia_gpu_count": 1, this is required
            "recipe_ephemeral_storage_size": 30,
        }

        validator = RecipeValidator(recipe)
        self.assertFalse(validator.validate(throw_exception=False).is_valid())


    def test_valid_recipe_input_object_storage(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 1,
            "recipe_ephemeral_storage_size": 30,
            "input_object_storage": [
                {
                    "bucket_name": "corrino-huggingface-models",
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = RecipeValidator(recipe)
        self.assertTrue(validator.validate().is_valid())


    def test_valid_recipe_output_object_storage(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 1,
            "recipe_ephemeral_storage_size": 30,
            "output_object_storage": [
                {
                    "bucket_name": "corrino-huggingface-models",
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = RecipeValidator(recipe)
        self.assertTrue(validator.validate().is_valid())

    def test_valid_recipe_object_storage_mount_location_adjustment(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 800,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 1,
            "recipe_ephemeral_storage_size": 30,
            "output_object_storage": [
                {
                    "bucket_name": "corrino-huggingface-models",
                    "mount_location": "input/models",
                    "volume_size_in_gbs": 50
                }],
            "input_object_storage": [
                {
                    "bucket_name": "corrino-huggingface-models",
                    "mount_location": "whatever/is/here",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        cmd = Digest()
        cmd.accept_contract_recipe(recipe)

        for key, value in recipe.items():
            if key in [Digest.recipe_key_input_object_storage, Digest.recipe_key_output_object_storage]:
                object_list = value
                for obj in object_list:
                    volume_mount_location = obj[Digest.recipe_key_object_storage_mount_location]
                    self.assertTrue(volume_mount_location.startswith('/'))


    def test_invalid_recipe_json_schema(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
        }  # very much invalid

        with self.assertRaises(RuntimeError):
            validator = RecipeValidator(recipe)
            validator.validate(throw_exception=True)
            self.assertFalse(True, msg="should not get to this line of code")
