import logging
from unittest import skip
from django.test import TestCase

from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest
from api.control_plane.validator import ApiContractValidator
from api.sdk.oci_dao import OciObjectStorageDao
from project import settings
from utils import JsonUtil
from utils.utils_file import FileUtil
from tests.utils.base import BaseAPITestCase

logger = logging.getLogger("control")

# @skip('skip / aComputeInterfaceTests')
class ComputeInterfaceTests(TestCase):

    @skip('skip /')
    def test_gpu_shape_availability_report(self):

        """
        Test retrieval of capacity report for a region
        """

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        records = ComputeInterface.get_gpu_shape_availability_report()
        self.assertIsNotNone(records)

    @skip('skip /')
    def test_specific_shape_availability_report(self):

        """
        Test retrieval of capacity report for a given shape
        """

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        shape_name = 'VM.Standard1.2'
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = 'VM.GPU.A10.1'
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = 'BM.GPU.MI300X.8'
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = 'BM.GPU.H100.8'
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)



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
        digest.set_canonical_name('123456789012345678901234567890123456789')
        self.assertEqual(Digest.canonical_name_max_length, len(digest.get_canonical_name()))

        digest.set_canonical_name('!@#$%^&*() doing something  -[]{}')
        self.assertEqual('doing-something', digest.get_canonical_name())

        digest.set_canonical_name('Recipe A-1.3')
        self.assertEqual('recipe-a-1-3', digest.get_canonical_name())


    def test_property_archival(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        digest.add_data('foo', 12345)
        digest.add_data('bar', "ok")
        digest.add_data('baz', {"this": "works"})

        digest.archive_property('baz')
        archives = digest.get_archived_properties()
        self.assertEqual(archives[0]['baz'], {"this": "works"})
        self.assertIsNone(digest.get_data('baz'))

@skip('skip / ExampleValidationTest')
class ExampleValidationTest(TestCase):
    """
    This test class is skipped because it required that example buckets exist which is problematic.
    """

    def test_valid_payload_examples(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        directory = settings.CP_JSON_SCHEMA_DIR + "payload_examples/"
        filenames = FileUtil.list_files_in_directory(directory, include_full_path=True)

        for filename in filenames:
            validator = ApiContractValidator()
            cmd = validator.validate_recipe(JsonUtil.load_from_file(filename))
            errors = cmd.get_validation_errors()
            self.assertEqual(errors, None, msg=filename)


@skip('skip / GpuValidationTest')
class GpuValidationTest(TestCase):

    # @skip('skip')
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

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())
        self.assertTrue(cmd.is_error())

        # validator = RecipeValidator(recipe)
        # self.assertFalse(validator.validate(throw_exception=False).is_valid())


    @skip('skip')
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

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())

        # validator = RecipeValidator(recipe)
        # self.assertFalse(validator.validate(throw_exception=False).is_valid())

# @skip('skip / SchemaValidationTest')
class SchemaValidationTest(BaseAPITestCase):

    def test_invalid_recipe_json_schema(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
        }  # very much invalid

        v = ApiContractValidator()
        cmd = v.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())

        # with self.assertRaises(RuntimeError):
        #     # validator = RecipeValidator(recipe)
        #     # validator.validate(throw_exception=True)
        #
        #     validator = ContractValidator()
        #     cmd = validator.validate_recipe(recipe=recipe)
        #     self.assertFalse(True, msg="should not get to this line of code")



@skip('skip / ArchitectureValidationTests')
class ArchitectureValidationTests(TestCase):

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

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())
        self.assertTrue(cmd.is_error())

        # validator = RecipeValidator(recipe)
        # self.assertFalse(validator.validate(throw_exception=False).is_valid())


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

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())
        self.assertTrue(cmd.is_error())

        # validator = RecipeValidator(recipe)
        # self.assertFalse(validator.validate(throw_exception=False).is_valid())



# @skip('skip / ObjectStorageValidatorTests')
class ObjectStorageValidatorTests(BaseAPITestCase):

    random_bucket_info = None

    @classmethod
    def get_random_bucket_info(cls):
        # Use our mock directly instead of relying on global imports
        from tests.settings.oci import MockOciObjectStorageDao
        
        if cls.random_bucket_info is None:
            bucket_list = MockOciObjectStorageDao.get_bucket_list()
            for bucket in bucket_list.data:
                cls.random_bucket_info = MockOciObjectStorageDao.get_bucket_info(bucket.name)
                break

        return cls.random_bucket_info

    # @skip('skip /')
    def test_valid_input_object_storage(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')


        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.2",
            "recipe_node_boot_volume_size_in_gbs": 200,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 2,
            "recipe_container_memory_size": 600,
            "recipe_ephemeral_storage_size": 180,
            "input_object_storage": [
                {
                    "bucket_name": self.get_random_bucket_info().name,
                    "mount_location": "/whatever/is/here",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_not_enough_gpus(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')


        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_boot_volume_size_in_gbs": 200,
            "recipe_node_pool_size": 1,
            "recipe_nvidia_gpu_count": 8,
            "recipe_container_memory_size": 600,
            "recipe_ephemeral_storage_size": 180,
            "input_object_storage": [
                {
                    "bucket_name": self.get_random_bucket_info().name,
                    "mount_location": "/whatever/is/here",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        #  expecting 1 error
        errors = cmd.get_validation_errors()
        self.assertEqual(len(errors), 1, msg=errors)

    # @skip('skip /')
    def test_invalid_bucket_not_accessible(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "output_object_storage": [
                {
                    "bucket_name": "this_bucket_does_not_exist",
                    "mount_location": "oops_no_leading_slash",
                    "volume_size_in_gbs": -50
                }
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())
        #  expecting 7 errors
        errors = cmd.get_validation_errors()
        self.assertEqual(len(errors), 7, msg=errors)

    # @skip('skip /')
    def test_invalid_overlapping_mount_locations(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "output_object_storage": [
                {
                    "bucket_name": "not-found-1",
                    "mount_location": "/overlapping",
                    "volume_size_in_gbs": 50
                }
            ],
            "input_object_storage": [
                {
                    "bucket_name": "not-found-2",
                    "mount_location": "/overlapping",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        self.assertTrue(cmd.is_validation_errors_detected())

        #  expecting
        #  2 instances of inaccessible bucket
        #  1 instance of overlapping mount locations

        errors = cmd.get_validation_errors()
        self.assertEqual(len(cmd.get_validation_errors()), 7, msg=errors)


    # @skip('skip /')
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
                    "bucket_name": self.get_random_bucket_info().name,
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)



        # validator = RecipeValidator(recipe)
        # self.assertTrue(validator.validate().is_valid())


    @skip('skip / this needs a valid par')
    def test_valid_recipe_input_object_storage_using_par(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        par = "https://objectstorage.us-ashburn-1.oraclecloud.com/p/0AC2S9JWPhV0MqEKQeBzthGIW7sjLaJPo-vtIa7kkZ699Y9J4m7CMOWySOBPx1yB/n/iduyx1qnmway/b/corrino-logs/o/"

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
                    "par": par,
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50,
                    "include": [".out"]
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)


    def test_invalid_recipe_input_object_storage_using_par(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        par = "https://objectstorage.us-ashburn-1.oraclecloud.com/p/BAD_BAD_BAD/b/whatever/o/"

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
                    "par": par,
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50,
                    "include": ".out"
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertTrue(cmd.is_validation_errors_detected(), msg=errors)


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
                    "bucket_name": self.get_random_bucket_info().name,
                    "mount_location": "/input/models",
                    "volume_size_in_gbs": 50
                }
            ]
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)



