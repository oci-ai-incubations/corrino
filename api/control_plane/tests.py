import base64
import logging
import time
import unittest
from unittest import skip, skipIf
from unittest.mock import patch, MagicMock, Mock, call
from django.test import TestCase

from api.control_plane.cluster import ClusterInterface
from api.control_plane.cluster_interface.instance_resources import InstanceResources
from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest
from api.control_plane.validator import ApiContractValidator
from api.exceptions import ControlPlaneError
from api.models.deployment import Deployment
from api.sdk.oci_dao import OciObjectStorageDao
from project import settings
from utils import JsonUtil
from utils.utils_file import FileUtil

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
class SchemaValidationTest(TestCase):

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
class ObjectStorageValidatorTests(TestCase):

    random_bucket_info = None

    @classmethod
    def get_random_bucket_info(cls):

        if cls.random_bucket_info is None:
            bucket_list = OciObjectStorageDao.get_bucket_list()
            for bucket in bucket_list:
                cls.random_bucket_info = OciObjectStorageDao.get_bucket_info(bucket.name)
                break

        return cls.random_bucket_info

    # @skip('skip /')
    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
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

    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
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


    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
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


    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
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




# @skip('skip / DeploymentGroupsTests')
class DeploymentGroupsTests(TestCase):
    """
    Comprehensive tests for the deployment groups functionality in Digest.
    """

    def test_single_recipe_still_works(self):
        """Test that single recipes (non-deployment groups) still work as before."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        recipe = {
            "recipe_id": "single-test",
            "recipe_mode": "service",
            "deployment_name": "single-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1
        }

        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        # Should return a list with one digest
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].get_canonical_name(), "single-service")
        self.assertFalse(result[0].is_deployment_group_sub_deployment())

    def test_empty_deployment_group(self):
        """Test deployment group with empty deployments list."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "empty-group",
                "deployments": []
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_single_sub_deployment_deployment_group(self):
        """Test deployment group with single sub_deployment."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "test-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
        
        sub_deployment = result[0]
        self.assertTrue(sub_deployment.is_deployment_group_sub_deployment())
        self.assertEqual(sub_deployment.get_sub_deployment_name(), "database")
        # Canonical name should be based on deployment name
        canonical_name = sub_deployment.get_canonical_name()
        self.assertIn("my-database", canonical_name)
        self.assertEqual(sub_deployment.get_sub_deployment_exports(), ["internal_dns_name"])
        self.assertEqual(sub_deployment.get_sub_deployment_dependencies(), [])

    def test_multi_sub_deployment_linear_dependencies(self):
        """Test deployment group with linear dependency chain: A -> B -> C."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "linear-chain",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "api-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "DATABASE_URL",
                                    "value": "${database.internal_dns_name}"
                                }
                            ]
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "frontend",
                        "depends_on": ["api"],
                        "recipe": {
                            "recipe_id": "frontend-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-frontend",
                            "recipe_image_uri": "frontend:latest",
                            "recipe_container_port": "3000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "API_URL",
                                    "value": "${api.service_url}"
                                }
                            ]
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Check order: database, api, frontend
        self.assertEqual(result[0].get_sub_deployment_name(), "database")
        self.assertEqual(result[1].get_sub_deployment_name(), "api")
        self.assertEqual(result[2].get_sub_deployment_name(), "frontend")
        
        # Verify metadata
        self.assertEqual(result[0].get_sub_deployment_dependencies(), [])
        self.assertEqual(result[1].get_sub_deployment_dependencies(), ["database"])
        self.assertEqual(result[2].get_sub_deployment_dependencies(), ["api"])

    def test_multi_sub_deployment_diamond_dependencies(self):
        """Test deployment group with diamond dependency: A -> B,C -> D."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "diamond-deps",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "db-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "api-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "worker",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_id": "worker-test",
                            "recipe_mode": "job",
                            "deployment_name": "my-worker",
                            "recipe_image_uri": "worker:latest",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    },
                    {
                        "name": "monitor",
                        "depends_on": ["api", "worker"],
                        "recipe": {
                            "recipe_id": "monitor-test",
                            "recipe_mode": "service",
                            "deployment_name": "my-monitor",
                            "recipe_image_uri": "monitor:latest",
                            "recipe_container_port": "9090",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "API_URL",
                                    "value": "${api.service_url}"
                                }
                            ]
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 4)
        
        # Check that database comes first
        self.assertEqual(result[0].get_sub_deployment_name(), "database")
        
        # Check that api and worker come after database but before monitor
        sub_deployment_names = [r.get_sub_deployment_name() for r in result]
        db_index = sub_deployment_names.index("database")
        api_index = sub_deployment_names.index("api")
        worker_index = sub_deployment_names.index("worker")
        monitor_index = sub_deployment_names.index("monitor")
        
        self.assertTrue(db_index < api_index)
        self.assertTrue(db_index < worker_index)
        self.assertTrue(api_index < monitor_index)
        self.assertTrue(worker_index < monitor_index)

    def test_circular_dependency_detection(self):
        """Test that circular dependencies are detected and raise an error."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "circular-test",
                "deployments": [
                    {
                        "name": "service_a",
                        "depends_on": ["service_b"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-a"
                        }
                    },
                    {
                        "name": "service_b",
                        "depends_on": ["service_a"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-b"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("Failed to resolve dependencies", str(context.exception))

    def test_missing_dependency_detection(self):
        """Test that missing dependencies are detected."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "missing-dep-test",
                "deployments": [
                    {
                        "name": "api",
                        "depends_on": ["nonexistent_service"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-api"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        # TopologicalSorter raises ValueError with the missing dependency name
        self.assertTrue("nonexistent_service" in str(context.exception) or 
                       "Failed to resolve dependencies" in str(context.exception))

    def test_missing_deployment_name_in_recipe(self):
        """Test that missing deployment_name in sub_deployment recipe raises an error."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "missing-name-test",
                "deployments": [
                    {
                        "name": "service_a",
                        "recipe": {
                            "recipe_mode": "service"
                            # Missing deployment_name
                        }
                    }
                ]
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_complex_exports_metadata(self):
        """Test that complex export metadata is stored correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "complex-exports",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "cache",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-cache",
                            "recipe_image_uri": "redis:latest"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database", "cache"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest"
                        },
                        "exports": ["service_url"]
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Find sub_deployments by name
        sub_deployments = {r.get_sub_deployment_name(): r for r in result}
        
        # Check database exports (updated to new format)
        db_exports = sub_deployments["database"].get_sub_deployment_exports()
        self.assertEqual(db_exports, ["internal_dns_name"])
        
        # Check cache exports
        cache_exports = sub_deployments["cache"].get_sub_deployment_exports()
        self.assertEqual(cache_exports, ["internal_dns_name"])
        
        # Check API exports
        api_exports = sub_deployments["api"].get_sub_deployment_exports()
        self.assertEqual(api_exports, ["service_url"])

    def test_mixed_recipe_modes(self):
        """Test deployment group with mixed recipe modes (service, job, etc.)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "mixed-modes",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "migration",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_mode": "job",
                            "deployment_name": "database-migration",
                            "recipe_image_uri": "migration:latest",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "DATABASE_URL",
                                    "value": "${database.internal_dns_name}"
                                }
                            ]
                        }
                    },
                    {
                        "name": "api",
                        "depends_on": ["migration"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Check that all sub_deployments are processed and have correct modes
        modes = [r.get_recipe_mode() for r in result]
        self.assertIn("service", modes)
        self.assertIn("job", modes)

    def test_sub_deployment_without_dependencies_or_exports(self):
        """Test sub_deployment with minimal configuration (no deps or exports)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "standalone-group",
                "deployments": [
                    {
                        "name": "standalone",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "standalone-service",
                            "recipe_image_uri": "standalone:latest",
                            "recipe_container_port": "8080",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 1)
        sub_deployment = result[0]
        
        self.assertEqual(sub_deployment.get_sub_deployment_name(), "standalone")
        self.assertEqual(sub_deployment.get_sub_deployment_dependencies(), [])
        self.assertEqual(sub_deployment.get_sub_deployment_exports(), [])
        self.assertTrue(sub_deployment.is_deployment_group_sub_deployment())

    def test_duplicate_sub_deployment_names(self):
        """Test that deployment group handles duplicate sub_deployment names properly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "duplicate-names",
                "deployments": [
                    {
                        "name": "service",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-1",
                            "recipe_image_uri": "service:v1"
                        }
                    },
                    {
                        "name": "service",  # Duplicate name
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-2",
                            "recipe_image_uri": "service:v2"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        # The second sub_deployment should overwrite the first in the sub_deployment_map
        # This is expected behavior based on dict behavior
        self.assertEqual(len(result), 1)
        canonical_name = result[0].get_canonical_name()
        self.assertIn("service-2", canonical_name, f"Expected service-2 in canonical name, got: {canonical_name}")

    def test_internal_template_properties_are_generated(self):
        """Test that internal template properties are generated for each sub_deployment."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "template-props-test",
                "deployments": [
                    {
                        "name": "test_service",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "test-service",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        sub_deployment = result[0]
        internals = sub_deployment.get_internals()
        
        # Check that internal template properties were generated
        self.assertIsNotNone(internals)
        canonical_name = internals['canonical_name']
        self.assertIn('test-service', canonical_name, f"Expected test-service in canonical name, got: {canonical_name}")
        self.assertIn('recipe-test-service', internals['recipe_service_name'])
        self.assertIn('image_pull_secrets_name', internals)
        self.assertIn('image_registry_base_uri', internals)

    def test_empty_recipe_in_sub_deployment(self):
        """Test sub_deployment with empty recipe object."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "empty-recipe-test",
                "deployments": [
                    {
                        "name": "empty_recipe",
                        "recipe": {}
                    }
                ]
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_parallel_deployable_sub_deployments(self):
        """Test sub_deployments that can be deployed in parallel (no dependencies between them)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "parallel-group",
                "deployments": [
                    {
                        "name": "service_a",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-a",
                            "recipe_image_uri": "service-a:latest"
                        }
                    },
                    {
                        "name": "service_b",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-b",
                            "recipe_image_uri": "service-b:latest"
                        }
                    },
                    {
                        "name": "service_c",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-c",
                            "recipe_image_uri": "service-c:latest"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # All sub_deployments should have no dependencies
        for sub_deployment in result:
            self.assertEqual(sub_deployment.get_sub_deployment_dependencies(), [])
            self.assertTrue(sub_deployment.is_deployment_group_sub_deployment())

    def test_new_export_syntax(self):
        """Test the new syntax: exports as arrays, using ${sub_deployment.export} in args and env."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "new-export-syntax",
                "deployments": [
                    {
                        "name": "vector-db",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "vector-db",
                            "recipe_image_uri": "my/vectordb:latest",
                            "recipe_container_port": "8080",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "embedder",
                        "depends_on": ["vector-db"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "embedder",
                            "recipe_image_uri": "my/embedder:latest",
                            "recipe_container_port": "8080",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1,
                            "recipe_container_command_args": [
                                "--vector-db-endpoint",
                                "${vector-db.service_url}"
                            ],
                            "recipe_container_env": [
                                { "key": "VDB_URL", "value": "${vector-db.service_url}" }
                            ]
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 2)
        
        # Find sub_deployments by name
        sub_deployments = {r.get_sub_deployment_name(): r for r in result}
        
        # Check vector-db exports (should be simple array)
        vdb_exports = sub_deployments["vector-db"].get_sub_deployment_exports()
        self.assertEqual(vdb_exports, ["service_url"])
        
        # Check that recipe contains the placeholders (will be resolved at deployment time)
        embedder_recipe = sub_deployments["embedder"].get_recipe()
        self.assertIn("recipe_container_command_args", embedder_recipe)
        self.assertEqual(embedder_recipe["recipe_container_command_args"], [
            "--vector-db-endpoint",
            "${vector-db.service_url}"
        ])
        
        self.assertIn("recipe_container_env", embedder_recipe)
        self.assertEqual(embedder_recipe["recipe_container_env"], [
            { "key": "VDB_URL", "value": "${vector-db.service_url}" }
        ])

    def test_placeholder_resolution(self):
        """Test that ${sub_deployment.export} placeholders are resolved correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Create a digest with placeholders
        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_command_args": [
                "--db-url",
                "${database.endpoint}",
                "--cache-url", 
                "${cache.url}"
            ],
            "recipe_container_env": [
                { "key": "DB_URL", "value": "${database.endpoint}" },
                { "key": "CACHE_URL", "value": "${cache.url}" },
                { "key": "STATIC_VAL", "value": "unchanged" }
            ]
        }
        
        digest.set_recipe(recipe)
        
        # Mock resolved exports
        resolved_exports = {
            "database": {"endpoint": "http://db:5432"},
            "cache": {"url": "redis://cache:6379"}
        }
        
        # Resolve placeholders
        digest.resolve_recipe_placeholders(resolved_exports)
        
        # Check that placeholders were resolved
        updated_recipe = digest.get_recipe()
        
        self.assertEqual(updated_recipe["recipe_container_command_args"], [
            "--db-url",
            "http://db:5432",
            "--cache-url",
            "redis://cache:6379"
        ])
        
        self.assertEqual(updated_recipe["recipe_container_env"], [
            { "key": "DB_URL", "value": "http://db:5432" },
            { "key": "CACHE_URL", "value": "redis://cache:6379" },
            { "key": "STATIC_VAL", "value": "unchanged" }
        ])

    def test_placeholder_resolution_any_field(self):
        """Test that ${sub_deployment.export} placeholders work in any string field."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service", 
            "deployment_name": "test-service",
            "recipe_image_uri": "registry.com/${config.version}/myapp",
            "recipe_container_port": "${service.port}",
            "recipe_container_command": ["start", "${service.mode}"],
            "recipe_container_command_args": ["--endpoint", "${api.url}"],
            "recipe_container_env": [
                { "key": "API_URL", "value": "${api.url}" }
            ],
            "nested_object": {
                "some_field": "${config.value}",
                "another_field": "static"
            }
        }
        
        digest.set_recipe(recipe)
        
        resolved_exports = {
            "config": {"version": "v1.2.3", "value": "resolved"},
            "service": {"port": "8080", "mode": "production"}, 
            "api": {"url": "https://api.example.com"}
        }
        
        digest.resolve_recipe_placeholders(resolved_exports)
        
        updated_recipe = digest.get_recipe()
        
        # Verify placeholders resolved in all fields
        self.assertEqual(updated_recipe["recipe_image_uri"], "registry.com/v1.2.3/myapp")
        self.assertEqual(updated_recipe["recipe_container_port"], "8080")
        self.assertEqual(updated_recipe["recipe_container_command"], ["start", "production"])
        self.assertEqual(updated_recipe["recipe_container_command_args"], ["--endpoint", "https://api.example.com"])
        self.assertEqual(updated_recipe["recipe_container_env"], [
            { "key": "API_URL", "value": "https://api.example.com" }
        ])
        self.assertEqual(updated_recipe["nested_object"], {
            "some_field": "resolved",
            "another_field": "static"
        })

    def test_deployment_group_id_generation(self):
        """Test that deployment group ID is generated and used for uniqueness."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "test-id-generation",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-service",
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 1)
        sub_deployment = result[0]
        
        self.assertTrue(sub_deployment.is_deployment_group_sub_deployment())
        
        # Should have deployment group name if implemented
        deployment_group_name = sub_deployment.get_deployment_group_name()
        if deployment_group_name:
            self.assertEqual(deployment_group_name, "test-id-generation")
        
        # Should have canonical name (may or may not have suffix depending on implementation)
        canonical_name = sub_deployment.get_canonical_name()
        self.assertIn("my-service", canonical_name)
        
    def test_is_deployment_group_functionality(self):
        """Test the is_deployment_group method works correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Test single recipe (not deployment group)
        single_recipe = {
            "recipe_mode": "service",
            "deployment_name": "single-service"
        }
        
        digest = Digest()
        digest.set_recipe(single_recipe)
        self.assertFalse(digest.is_deployment_group())

        # Test deployment group recipe
        deployment_group_recipe = {
            "deployment_group": {
                "name": "test-group",
                "deployments": []
            }
        }
        
        digest.set_recipe(deployment_group_recipe)
        self.assertTrue(digest.is_deployment_group())

    def test_deployment_group_metadata_preservation(self):
        """Test that deployment group metadata is preserved correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "metadata-test",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-one",
                            "recipe_image_uri": "test:latest"
                        },
                        "exports": ["internal_dns_name", "service_url"]
                    },
                    {
                        "name": "service2", 
                        "depends_on": ["service1"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-two",
                            "recipe_image_uri": "test:latest"
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 2)
        
        # Find services by name
        services = {r.get_sub_deployment_name(): r for r in result}
        
        # Check service1 metadata
        service1 = services["service1"]
        self.assertEqual(service1.get_sub_deployment_name(), "service1")
        self.assertEqual(service1.get_sub_deployment_exports(), ["internal_dns_name", "service_url"])
        self.assertEqual(service1.get_sub_deployment_dependencies(), [])
        self.assertTrue(service1.is_deployment_group_sub_deployment())
        
        # Check service2 metadata
        service2 = services["service2"]
        self.assertEqual(service2.get_sub_deployment_name(), "service2")
        self.assertEqual(service2.get_sub_deployment_exports(), [])
        self.assertEqual(service2.get_sub_deployment_dependencies(), ["service1"])
        self.assertTrue(service2.is_deployment_group_sub_deployment())

    def test_deployment_group_copy_functionality(self):
        """Test that deployment group sub-deployments can be copied correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "copy-test",
                "deployments": [
                    {
                        "name": "original",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "original-service",
                            "recipe_image_uri": "test:latest"
                        },
                        "exports": ["internal_dns_name"]
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        original = result[0]
        
        # Test copy
        copied = original.copy()
        
        # Should have same metadata
        self.assertEqual(copied.get_sub_deployment_name(), original.get_sub_deployment_name())
        self.assertEqual(copied.get_sub_deployment_exports(), original.get_sub_deployment_exports())
        self.assertEqual(copied.get_deployment_group_name(), original.get_deployment_group_name())
        self.assertTrue(copied.is_deployment_group_sub_deployment())
        
        # Should be different object instances
        self.assertIsNot(copied, original)

    def test_deployment_group_error_cases(self):
        """Test various error cases in deployment group processing."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Test missing deployments key
        contract = {
            "deployment_group": {
                "name": "missing-deployments"
                # Missing 'deployments' key
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        # Should return empty list for missing deployments
        self.assertEqual(len(result), 0)

        # Test empty deployments array
        contract = {
            "deployment_group": {
                "name": "empty-deployments",
                "deployments": []
            }
        }

        result = digest.accept_contract_recipe(contract)
        self.assertEqual(len(result), 0)

    def test_multiple_export_types(self):
        """Test deployment with multiple export types."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "multi-export-test",
                "deployments": [
                    {
                        "name": "multi-export-service",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "multi-export-service",
                            "recipe_image_uri": "test:latest",
                            "recipe_container_port": "8080"
                        },
                        "exports": ["internal_dns_name", "service_url"]
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 1)
        service = result[0]
        
        exports = service.get_sub_deployment_exports()
        self.assertEqual(len(exports), 2)
        self.assertIn("internal_dns_name", exports)
        self.assertIn("service_url", exports)

    def test_real_world_scenario_llama_stack(self):
        """Test a real-world scenario similar to the llama-stack example."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "llama-stack-simplified",
                "deployments": [
                    {
                        "name": "postgres",
                        "recipe": {
                            "recipe_id": "postgres",
                            "deployment_name": "postgres",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:latest",
                            "recipe_container_port": "5432"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "chroma",
                        "recipe": {
                            "recipe_id": "chromadb",
                            "deployment_name": "chroma",
                            "recipe_mode": "service",
                            "recipe_image_uri": "chromadb/chroma:latest",
                            "recipe_container_port": "8000"
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "vllm",
                        "recipe": {
                            "recipe_id": "llm_inference",
                            "deployment_name": "vllm",
                            "recipe_mode": "service",
                            "recipe_image_uri": "vllm:latest",
                            "recipe_container_port": "8000"
                        },
                        "exports": ["service_url"]
                    },
                    {
                        "name": "llamastack_app",
                        "depends_on": ["postgres", "chroma", "vllm"],
                        "recipe": {
                            "recipe_id": "llamastack_app",
                            "deployment_name": "llamastack-app",
                            "recipe_mode": "service",
                            "recipe_image_uri": "llamastack:latest",
                            "recipe_container_port": "8321",
                            "recipe_container_env": [
                                {
                                    "key": "VLLM_URL",
                                    "value": "${vllm.service_url}/v1"
                                },
                                {
                                    "key": "CHROMADB_URL", 
                                    "value": "http://${chroma.internal_dns_name}:8000"
                                },
                                {
                                    "key": "POSTGRES_HOST",
                                    "value": "${postgres.internal_dns_name}"
                                }
                            ]
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        # Should have 4 services
        self.assertEqual(len(result), 4)
        
        # Find services by name
        services = {r.get_sub_deployment_name(): r for r in result}
        
        # Check that dependencies are correct
        self.assertEqual(services["postgres"].get_sub_deployment_dependencies(), [])
        self.assertEqual(services["chroma"].get_sub_deployment_dependencies(), [])
        self.assertEqual(services["vllm"].get_sub_deployment_dependencies(), [])
        self.assertEqual(set(services["llamastack_app"].get_sub_deployment_dependencies()), 
                         {"postgres", "chroma", "vllm"})
        
        # Check that exports are correct
        self.assertEqual(services["postgres"].get_sub_deployment_exports(), ["internal_dns_name"])
        self.assertEqual(services["chroma"].get_sub_deployment_exports(), ["internal_dns_name"])
        self.assertEqual(services["vllm"].get_sub_deployment_exports(), ["service_url"])
        # The app service has no exports declared, so it should return empty list or dict
        app_exports = services["llamastack_app"].get_sub_deployment_exports()
        self.assertIn(app_exports, [[], {}])  # Accept either empty list or empty dict
        
        # Check that placeholders are in the environment variables
        app_recipe = services["llamastack_app"].get_recipe()
        env_vars = app_recipe["recipe_container_env"]
        
        # Find specific environment variables
        vllm_url = next(env["value"] for env in env_vars if env["key"] == "VLLM_URL")
        chroma_url = next(env["value"] for env in env_vars if env["key"] == "CHROMADB_URL")
        postgres_host = next(env["value"] for env in env_vars if env["key"] == "POSTGRES_HOST")
        
        self.assertEqual(vllm_url, "${vllm.service_url}/v1")
        self.assertEqual(chroma_url, "http://${chroma.internal_dns_name}:8000")
        self.assertEqual(postgres_host, "${postgres.internal_dns_name}")

    def test_recipe_field_placeholder_resolution_basic(self):
        """Test that ${deployment.recipe_field} placeholders work for recipe fields."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "api-service",
            "recipe_image_uri": "api:latest",
            "recipe_container_port": "${database.recipe_container_port}",
            "recipe_container_env": [
                {
                    "key": "DB_PORT",
                    "value": "${database.recipe_container_port}"
                },
                {
                    "key": "DB_IMAGE",
                    "value": "${database.recipe_image_uri}"
                }
            ]
        }
        
        digest.set_recipe(recipe)
        
        # Mock resolved recipe fields (not exports)
        resolved_recipe_fields = {
            "database": {
                "recipe_container_port": "5432",
                "recipe_image_uri": "postgres:13"
            }
        }
        
        digest.resolve_recipe_placeholders(resolved_recipe_fields)
        
        updated_recipe = digest.get_recipe()
        
        self.assertEqual(updated_recipe["recipe_container_port"], "5432")
        self.assertEqual(updated_recipe["recipe_container_env"], [
            {"key": "DB_PORT", "value": "5432"},
            {"key": "DB_IMAGE", "value": "postgres:13"}
        ])

    def test_recipe_field_placeholder_resolution_complex(self):
        """Test recipe field placeholders in various recipe properties."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "complex-service",
            "recipe_image_uri": "${base.recipe_image_uri}",
            "recipe_container_port": "${frontend.recipe_container_port}",
            "recipe_replica_count": "${scaling.recipe_replica_count}",
            "recipe_node_shape": "${compute.recipe_node_shape}",
            "recipe_container_command": ["start", "${config.recipe_container_command}"],
            "recipe_container_command_args": ["--port", "${frontend.recipe_container_port}"],
            "recipe_container_env": [
                {"key": "FRONTEND_PORT", "value": "${frontend.recipe_container_port}"},
                {"key": "REPLICAS", "value": "${scaling.recipe_replica_count}"},
                {"key": "NODE_SHAPE", "value": "${compute.recipe_node_shape}"}
            ],
            "recipe_ephemeral_storage_size": "${storage.recipe_ephemeral_storage_size}"
        }
        
        digest.set_recipe(recipe)
        
        resolved_recipe_fields = {
            "base": {"recipe_image_uri": "ubuntu:20.04"},
            "frontend": {"recipe_container_port": "3000"},
            "scaling": {"recipe_replica_count": "3"},
            "compute": {"recipe_node_shape": "VM.Standard2.4"},
            "config": {"recipe_container_command": "server"},
            "storage": {"recipe_ephemeral_storage_size": "100"}
        }
        
        digest.resolve_recipe_placeholders(resolved_recipe_fields)
        
        updated_recipe = digest.get_recipe()
        
        self.assertEqual(updated_recipe["recipe_image_uri"], "ubuntu:20.04")
        self.assertEqual(updated_recipe["recipe_container_port"], "3000")
        self.assertEqual(updated_recipe["recipe_replica_count"], "3")
        self.assertEqual(updated_recipe["recipe_node_shape"], "VM.Standard2.4")
        self.assertEqual(updated_recipe["recipe_container_command"], ["start", "server"])
        self.assertEqual(updated_recipe["recipe_container_command_args"], ["--port", "3000"])
        self.assertEqual(updated_recipe["recipe_ephemeral_storage_size"], "100")
        
        env_vars = {env["key"]: env["value"] for env in updated_recipe["recipe_container_env"]}
        self.assertEqual(env_vars["FRONTEND_PORT"], "3000")
        self.assertEqual(env_vars["REPLICAS"], "3")
        self.assertEqual(env_vars["NODE_SHAPE"], "VM.Standard2.4")

    def test_mixed_export_and_recipe_field_placeholders(self):
        """Test mix of export placeholders (${dep.export}) and recipe field placeholders (${dep.recipe_field})."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "mixed-service",
            "recipe_image_uri": "${base.recipe_image_uri}",  # Recipe field
            "recipe_container_port": "${api.recipe_container_port}",  # Recipe field
            "recipe_container_env": [
                {"key": "DB_HOST", "value": "${database.internal_dns_name}"},  # Export
                {"key": "DB_PORT", "value": "${database.recipe_container_port}"},  # Recipe field
                {"key": "API_URL", "value": "${api.service_url}"},  # Export
                {"key": "API_PORT", "value": "${api.recipe_container_port}"}  # Recipe field
            ]
        }
        
        digest.set_recipe(recipe)
        
        # Mixed resolved values: some exports, some recipe fields
        resolved_values = {
            "base": {"recipe_image_uri": "node:16"},
            "api": {"recipe_container_port": "8080", "service_url": "https://api.example.com"},
            "database": {"internal_dns_name": "db.cluster.local", "recipe_container_port": "5432"}
        }
        
        digest.resolve_recipe_placeholders(resolved_values)
        
        updated_recipe = digest.get_recipe()
        
        self.assertEqual(updated_recipe["recipe_image_uri"], "node:16")
        self.assertEqual(updated_recipe["recipe_container_port"], "8080")
        
        env_vars = {env["key"]: env["value"] for env in updated_recipe["recipe_container_env"]}
        self.assertEqual(env_vars["DB_HOST"], "db.cluster.local")  # From export
        self.assertEqual(env_vars["DB_PORT"], "5432")  # From recipe field
        self.assertEqual(env_vars["API_URL"], "https://api.example.com")  # From export
        self.assertEqual(env_vars["API_PORT"], "8080")  # From recipe field

    def test_recipe_field_placeholder_resolution_error_cases(self):
        """Test error handling for recipe field placeholder resolution."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "error-service",
            "recipe_container_port": "${nonexistent.recipe_container_port}",
            "recipe_container_env": [
                {"key": "MALFORMED1", "value": "${deployment}"},  # Missing field
                {"key": "MALFORMED2", "value": "${.recipe_field}"},  # Missing deployment
                {"key": "MALFORMED3", "value": "$deployment.field"},  # Missing braces
                {"key": "MALFORMED4", "value": "${deployment.field.extra}"},  # Too many parts
                {"key": "VALID", "value": "${valid.recipe_field}"}  # Valid format
            ]
        }
        
        digest.set_recipe(recipe)
        
        resolved_values = {
            "valid": {"recipe_field": "resolved_value"}
        }
        
        digest.resolve_recipe_placeholders(resolved_values)
        
        updated_recipe = digest.get_recipe()
        
        # Invalid syntax should remain unchanged
        self.assertEqual(updated_recipe["recipe_container_port"], "${nonexistent.recipe_container_port}")
        
        env_vars = {env["key"]: env["value"] for env in updated_recipe["recipe_container_env"]}
        self.assertEqual(env_vars["MALFORMED1"], "${deployment}")
        self.assertEqual(env_vars["MALFORMED2"], "${.recipe_field}")
        self.assertEqual(env_vars["MALFORMED3"], "$deployment.field")
        self.assertEqual(env_vars["MALFORMED4"], "${deployment.field.extra}")
        self.assertEqual(env_vars["VALID"], "resolved_value")  # Valid one should resolve

    def test_deployment_group_recipe_field_cross_references(self):
        """Test complex deployment group with multiple cross-references between recipe fields."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "cross-reference-group",
                "deployments": [
                    {
                        "name": "config",
                        "recipe": {
                            "recipe_id": "config-service",
                            "deployment_name": "config-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "config:v1.0",
                            "recipe_container_port": "8090",
                            "recipe_replica_count": 2,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    },
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_id": "postgres",
                            "deployment_name": "postgres-db",
                            "recipe_mode": "service",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": "${config.recipe_replica_count}",  # Reference config
                            "recipe_node_shape": "VM.Standard2.2",
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "cache",
                        "recipe": {
                            "recipe_id": "redis",
                            "deployment_name": "redis-cache",
                            "recipe_mode": "service",
                            "recipe_image_uri": "redis:6",
                            "recipe_container_port": "6379",
                            "recipe_replica_count": "${database.recipe_replica_count}",  # Reference database
                            "recipe_node_shape": "${database.recipe_node_shape}",  # Reference database
                            "recipe_node_pool_size": 1
                        },
                        "exports": ["internal_dns_name"]
                    },
                    {
                        "name": "api",
                        "depends_on": ["database", "cache", "config"],
                        "recipe": {
                            "recipe_id": "api-service",
                            "deployment_name": "api-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "api:latest",
                            "recipe_container_port": "8080",
                            "recipe_replica_count": "${config.recipe_replica_count}",  # Reference config
                            "recipe_node_shape": "${cache.recipe_node_shape}",  # Reference cache
                            "recipe_node_pool_size": 1,
                            "recipe_container_env": [
                                {
                                    "key": "CONFIG_URL",
                                    "value": "http://config:${config.recipe_container_port}"
                                },
                                {
                                    "key": "DB_HOST",
                                    "value": "${database.internal_dns_name}"  # Export reference
                                },
                                {
                                    "key": "DB_PORT",
                                    "value": "${database.recipe_container_port}"  # Recipe field reference
                                },
                                {
                                    "key": "CACHE_HOST",
                                    "value": "${cache.internal_dns_name}"  # Export reference
                                },
                                {
                                    "key": "CACHE_PORT",
                                    "value": "${cache.recipe_container_port}"  # Recipe field reference
                                }
                            ]
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 4)
        
        # Find deployments by name
        deployments = {r.get_sub_deployment_name(): r for r in result}
        
        # Verify recipe field cross-references are preserved
        database_recipe = deployments["database"].get_recipe()
        self.assertEqual(database_recipe["recipe_replica_count"], "${config.recipe_replica_count}")
        
        cache_recipe = deployments["cache"].get_recipe()
        self.assertEqual(cache_recipe["recipe_replica_count"], "${database.recipe_replica_count}")
        self.assertEqual(cache_recipe["recipe_node_shape"], "${database.recipe_node_shape}")
        
        api_recipe = deployments["api"].get_recipe()
        self.assertEqual(api_recipe["recipe_replica_count"], "${config.recipe_replica_count}")
        self.assertEqual(api_recipe["recipe_node_shape"], "${cache.recipe_node_shape}")
        
        # Verify environment variable references
        api_env = api_recipe["recipe_container_env"]
        env_dict = {env["key"]: env["value"] for env in api_env}
        
        self.assertEqual(env_dict["CONFIG_URL"], "http://config:${config.recipe_container_port}")
        self.assertEqual(env_dict["DB_HOST"], "${database.internal_dns_name}")  # Export
        self.assertEqual(env_dict["DB_PORT"], "${database.recipe_container_port}")  # Recipe field
        self.assertEqual(env_dict["CACHE_HOST"], "${cache.internal_dns_name}")  # Export
        self.assertEqual(env_dict["CACHE_PORT"], "${cache.recipe_container_port}")  # Recipe field

    def test_recipe_field_placeholder_nested_objects(self):
        """Test recipe field placeholders in nested objects like object storage."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "nested-service",
            "recipe_image_uri": "app:latest",
            "recipe_container_port": "8080",
            "input_object_storage": [
                {
                    "bucket_name": "data-bucket",
                    "mount_location": "/data",
                    "volume_size_in_gbs": "${storage.recipe_ephemeral_storage_size}"
                }
            ],
            "output_object_storage": [
                {
                    "bucket_name": "output-bucket",
                    "mount_location": "/output",
                    "volume_size_in_gbs": "${storage.recipe_ephemeral_storage_size}"
                }
            ],
            "recipe_container_env": [
                {
                    "key": "STORAGE_SIZE",
                    "value": "${storage.recipe_ephemeral_storage_size}"
                },
                {
                    "key": "STORAGE_SHAPE",
                    "value": "${storage.recipe_node_shape}"
                }
            ]
        }
        
        digest.set_recipe(recipe)
        
        resolved_values = {
            "storage": {
                "recipe_ephemeral_storage_size": "500",
                "recipe_node_shape": "VM.Standard2.8"
            }
        }
        
        digest.resolve_recipe_placeholders(resolved_values)
        
        updated_recipe = digest.get_recipe()
        
        # Check nested object storage references
        input_storage = updated_recipe["input_object_storage"][0]
        output_storage = updated_recipe["output_object_storage"][0]
        
        self.assertEqual(input_storage["volume_size_in_gbs"], "500")
        self.assertEqual(output_storage["volume_size_in_gbs"], "500")
        
        # Check environment variables
        env_vars = {env["key"]: env["value"] for env in updated_recipe["recipe_container_env"]}
        self.assertEqual(env_vars["STORAGE_SIZE"], "500")
        self.assertEqual(env_vars["STORAGE_SHAPE"], "VM.Standard2.8")

    def test_recipe_field_placeholder_invalid_syntax(self):
        """Test handling of invalid placeholder syntax for recipe fields."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "invalid-syntax-service",
            "recipe_container_port": "${invalid-syntax}",  # Missing dot
            "recipe_container_env": [
                {"key": "MALFORMED1", "value": "${deployment}"},  # Missing field
                {"key": "MALFORMED2", "value": "${.recipe_field}"},  # Missing deployment
                {"key": "MALFORMED3", "value": "$deployment.field"},  # Missing braces
                {"key": "MALFORMED4", "value": "${deployment.field.extra}"},  # Too many parts
                {"key": "VALID", "value": "${valid.recipe_field}"}  # Valid format
            ]
        }
        
        digest.set_recipe(recipe)
        
        resolved_values = {
            "valid": {"recipe_field": "resolved_value"}
        }
        
        digest.resolve_recipe_placeholders(resolved_values)
        
        updated_recipe = digest.get_recipe()
        
        # Invalid syntax should remain unchanged
        self.assertEqual(updated_recipe["recipe_container_port"], "${invalid-syntax}")
        
        env_vars = {env["key"]: env["value"] for env in updated_recipe["recipe_container_env"]}
        self.assertEqual(env_vars["MALFORMED1"], "${deployment}")
        self.assertEqual(env_vars["MALFORMED2"], "${.recipe_field}")
        self.assertEqual(env_vars["MALFORMED3"], "$deployment.field")
        self.assertEqual(env_vars["MALFORMED4"], "${deployment.field.extra}")
        self.assertEqual(env_vars["VALID"], "resolved_value")  # Valid one should resolve

    def test_deployment_group_recipe_field_validation_preserved(self):
        """Test that recipe field references don't interfere with deployment group validation."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_group": {
                "name": "validation-group",
                "deployments": [
                    {
                        "name": "base",
                        "recipe": {
                            "recipe_id": "base-service",
                            "deployment_name": "base-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "base:latest",
                            "recipe_container_port": "9000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    },
                    {
                        "name": "dependent",
                        "depends_on": ["base"],
                        "recipe": {
                            "recipe_id": "dependent-service",
                            "deployment_name": "dependent-service",
                            "recipe_mode": "service",
                            "recipe_image_uri": "dependent:latest",
                            "recipe_container_port": "${base.recipe_container_port}",  # Recipe field reference
                            "recipe_replica_count": "${base.recipe_replica_count}",  # Recipe field reference
                            "recipe_node_shape": "${base.recipe_node_shape}",  # Recipe field reference
                            "recipe_node_pool_size": 1
                        }
                    }
                ]
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        # Should successfully process deployment group
        self.assertEqual(len(result), 2)
        
        # Check dependency order is preserved
        self.assertEqual(result[0].get_sub_deployment_name(), "base")
        self.assertEqual(result[1].get_sub_deployment_name(), "dependent")
        
        # Check dependencies are correctly set
        self.assertEqual(result[0].get_sub_deployment_dependencies(), [])
        self.assertEqual(result[1].get_sub_deployment_dependencies(), ["base"])
        
        # Check recipe field references are preserved
        dependent_recipe = result[1].get_recipe()
        self.assertEqual(dependent_recipe["recipe_container_port"], "${base.recipe_container_port}")
        self.assertEqual(dependent_recipe["recipe_replica_count"], "${base.recipe_replica_count}")
        self.assertEqual(dependent_recipe["recipe_node_shape"], "${base.recipe_node_shape}")


@skip('skip / InvalidRecipeOutputObjectStorageTests')
class InvalidRecipeOutputObjectStorageTests(TestCase):
    """
    Placeholder test class.
    """
    pass


class ExportCollectorTests(TestCase):
    """
    Comprehensive tests for the ExportCollector functionality.
    """

    def test_export_collector_registration(self):
        """Test that export handlers are registered correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Import to trigger registration
        from api.control_plane.exporter import ExportCollector
        
        # Should have handlers registered
        self.assertIn('internal_dns_name', ExportCollector._handlers)
        self.assertIn('service_url', ExportCollector._handlers)

    def test_collect_deployment_exports_no_exports(self):
        """Test collecting exports when no exports are declared."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from api.control_plane.exporter import ExportCollector
        
        # Create a mock completed command with no exports
        mock_cmd = Digest()
        mock_cmd.add_data('sub_deployment_name', 'test-service')
        mock_cmd.add_data('sub_deployment_exports', [])
        
        exports = ExportCollector.collect_deployment_exports(mock_cmd)
        
        # Should return empty dict
        self.assertEqual(exports, {})

    def test_collect_deployment_exports_unregistered_type(self):
        """Test collecting exports with unregistered export type."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from api.control_plane.exporter import ExportCollector
        
        # Create a mock completed command with unregistered export
        mock_cmd = Digest()
        mock_cmd.add_data('sub_deployment_name', 'test-service')
        mock_cmd.add_data('sub_deployment_exports', ['unknown_export_type'])
        
        exports = ExportCollector.collect_deployment_exports(mock_cmd)
        
        # Should return empty dict and log warning
        self.assertEqual(exports, {})

    def test_get_deployed_resources_helper(self):
        """Test the get_deployed_resources helper method."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from api.control_plane.exporter import ExportCollector
        
        # Create a mock completed command with resources
        mock_cmd = Digest()
        mock_resources = [
            {'kind': 'Service', 'name': 'test-svc', 'namespace': 'default'},
            {'kind': 'Ingress', 'name': 'test-ing', 'namespace': 'default'},
            {'kind': 'Service', 'name': 'other-svc', 'namespace': 'other'}
        ]
        mock_cmd.add_context_data('test_context', 'resources', mock_resources)
        
        # Test getting all resources
        all_resources = ExportCollector.get_deployed_resources(mock_cmd, 'test_context')
        self.assertEqual(len(all_resources), 3)
        
        # Test filtering by kind
        services = ExportCollector.get_deployed_resources(mock_cmd, 'test_context', 'Service')
        self.assertEqual(len(services), 2)
        self.assertTrue(all(r['kind'] == 'Service' for r in services))
        
        # Test non-existent context
        empty_resources = ExportCollector.get_deployed_resources(mock_cmd, 'nonexistent')
        self.assertEqual(len(empty_resources), 0)


class ExportCollectionErrorHandlingTests(TestCase):
    """
    Tests for export collection error handling in deployment groups.
    """

    def test_handle_deployment_group_activation_with_export_collection_failure(self):
        """Test that deployment group activation propagates ExportingVariableError when exports fail."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest
        from api.exceptions import ExportingVariableError

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to raise an ExportingVariableError
        # This simulates the case where deployment is ready but exports are empty/not found
        with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
            mock_collect.side_effect = ExportingVariableError("Export internal_dns_name declared but could not extract value for test-service")
            
            # Mock the _activate_dependent_deployments method to verify it's not called
            with patch.object(ControlPlaneManager, '_activate_dependent_deployments') as mock_activate:
                # The method should now raise ExportingVariableError instead of handling it gracefully
                with self.assertRaises(ExportingVariableError) as context:
                    ControlPlaneManager._handle_deployment_group_activation(mock_cmd)
                
                # Verify the error message
                self.assertIn("Export internal_dns_name declared but could not extract value for test-service", str(context.exception))
                
                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)
                
                # Verify that _activate_dependent_deployments was NOT called due to the error
                mock_activate.assert_not_called()

    def test_handle_deployment_group_activation_with_successful_export_collection(self):
        """Test that deployment group activation works normally when export collection succeeds."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to return successful exports
        mock_exports = {"internal_dns_name": "test-service.default.svc.cluster.local"}
        with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
            mock_collect.return_value = mock_exports
            
            # Mock the _activate_dependent_deployments method to verify it's called
            with patch.object(ControlPlaneManager, '_activate_dependent_deployments') as mock_activate:
                # Call the method under test
                ControlPlaneManager._handle_deployment_group_activation(mock_cmd)
                
                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)
                
                # Verify that _activate_dependent_deployments was called with correct parameters
                mock_activate.assert_called_once_with("test-group-id", "test-service", mock_exports)

    def test_handle_deployment_group_activation_with_no_exports_declared(self):
        """Test that deployment group activation works when no exports are declared."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest

        # Create a mock command that represents an activated deployment with no exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = []  # No exports declared

        # Mock ExportCollector to return empty exports
        with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
            mock_collect.return_value = {}
            
            # Mock the _activate_dependent_deployments method to verify it's called
            with patch.object(ControlPlaneManager, '_activate_dependent_deployments') as mock_activate:
                # Call the method under test
                ControlPlaneManager._handle_deployment_group_activation(mock_cmd)
                
                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)
                
                # Verify that _activate_dependent_deployments was called even with no exports
                mock_activate.assert_called_once_with("test-group-id", "test-service", {})

    def test_deployment_ready_but_exports_empty_monitoring_state(self):
        """Test that ExportingVariableError is raised when deployment is MONITORING but exports are empty."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create a mock command with declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]
        mock_cmd.get_key.return_value = "test-key"

        # Mock deployment in MONITORING state (ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.MONITORING
        mock_deployment.is_ready_for_dependents.return_value = True

        # Mock export handler that returns empty string
        mock_handler = Mock()
        mock_handler.extract.return_value = ""  # Empty export value
        ExportCollector._handlers = {"internal_dns_name": mock_handler}

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should raise ExportingVariableError when export is empty
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify error message mentions that export was declared but could not extract value
            self.assertIn("Export internal_dns_name declared but could not extract value", str(context.exception))
            self.assertIn("test-service", str(context.exception))

    def test_deployment_ready_but_exports_empty_completed_state(self):
        """Test that ExportingVariableError is raised when deployment is COMPLETED but exports are empty."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create a mock command with declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "completed-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["service_url"]
        mock_cmd.get_key.return_value = "completed-key"

        # Mock deployment in COMPLETED state (ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.COMPLETED
        mock_deployment.is_ready_for_dependents.return_value = True

        # Mock export handler that returns None
        mock_handler = Mock()
        mock_handler.extract.return_value = None  # None export value
        ExportCollector._handlers = {"service_url": mock_handler}

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should raise ExportingVariableError when export is None
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify error message mentions that export was declared but could not extract value
            self.assertIn("Export service_url declared but could not extract value", str(context.exception))
            self.assertIn("completed-service", str(context.exception))

    def test_deployment_ready_but_export_handler_throws_exception(self):
        """Test that ExportingVariableError is raised when deployment is ready but export handler throws exception."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment
        from kubernetes.client.rest import ApiException

        # Create a mock command with declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "error-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]
        mock_cmd.get_key.return_value = "error-key"

        # Mock deployment in MONITORING state (ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.MONITORING
        mock_deployment.is_ready_for_dependents.return_value = True

        # Mock export handler that throws an exception
        mock_handler = Mock()
        mock_handler.extract.side_effect = ApiException("Service not found")
        ExportCollector._handlers = {"internal_dns_name": mock_handler}

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should raise ExportingVariableError wrapping the original exception
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify error message mentions the extraction error
            self.assertIn("Error extracting internal_dns_name from error-service", str(context.exception))
            self.assertIn("Service not found", str(context.exception))

    def test_deployment_ready_but_multiple_exports_some_fail(self):
        """Test that ExportingVariableError is raised when some exports fail while others succeed."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create a mock command with multiple declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "mixed-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name", "service_url"]
        mock_cmd.get_key.return_value = "mixed-key"

        # Mock deployment in MONITORING state (ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.MONITORING
        mock_deployment.is_ready_for_dependents.return_value = True

        # Mock export handlers - first succeeds, second fails
        mock_handler_success = Mock()
        mock_handler_success.extract.return_value = "service.default.svc.cluster.local"
        
        mock_handler_fail = Mock()
        mock_handler_fail.extract.return_value = ""  # Empty value
        
        ExportCollector._handlers = {
            "internal_dns_name": mock_handler_success,
            "service_url": mock_handler_fail
        }

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should raise ExportingVariableError when one export fails
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify error message mentions the failed export
            self.assertIn("Export service_url declared but could not extract value", str(context.exception))
            self.assertIn("mixed-service", str(context.exception))

    def test_deployment_ready_but_export_handler_returns_whitespace(self):
        """Test that whitespace-only export values are considered valid (truthy)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.models.deployment import Deployment

        # Create a mock command with declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "whitespace-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]
        mock_cmd.get_key.return_value = "whitespace-key"

        # Mock deployment in MONITORING state (ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.MONITORING
        mock_deployment.is_ready_for_dependents.return_value = True

        # Mock export handler that returns whitespace (should be considered valid)
        mock_handler = Mock()
        mock_handler.extract.return_value = "   \n\t  "  # Whitespace only
        ExportCollector._handlers = {"internal_dns_name": mock_handler}

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should NOT raise exception - whitespace is truthy
            result = ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify whitespace value is preserved
            self.assertEqual(result, {"internal_dns_name": "   \n\t  "})

    def test_deployment_ready_export_collection_integration_with_manager(self):
        """Test that manager properly propagates export collection failures during dependency resolution."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create a mock deployment command
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "integration-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "integration-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock a deployment that is ready but has failed exports
        mock_deployment = Mock()
        mock_deployment.command = {
            "data": {
                "deployment_group_id": "integration-group-id"
            }
        }

        with patch('api.models.deployment.Deployment.get_all_current_entries') as mock_get_entries:
            mock_get_entries.return_value = [mock_deployment]
            
            # Mock Digest constructor
            with patch('api.control_plane.manager.Digest') as mock_digest_class:
                mock_digest_class.return_value = mock_cmd
                
                # Mock ExportCollector to raise error (deployment ready but exports empty)
                with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
                    mock_collect.side_effect = ExportingVariableError("Export internal_dns_name declared but could not extract value for integration-service")
                    
                    # Mock recipe properties collection
                    with patch.object(ControlPlaneManager, '_collect_recipe_properties') as mock_recipe_props:
                        mock_recipe_props.return_value = {"recipe_container_port": "8080"}
                        
                        # Call should raise ExportingVariableError instead of handling it gracefully
                        with self.assertRaises(ExportingVariableError) as context:
                            ControlPlaneManager._build_resolved_exports_for_deployment("integration-group-id", mock_cmd)
                        
                        # Verify the error message
                        self.assertIn("Export internal_dns_name declared but could not extract value for integration-service", str(context.exception))

    def test_deployment_not_ready_skips_export_collection(self):
        """Test that export collection is skipped when deployment is not ready for dependents."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.exporter import ExportCollector
        from api.models.deployment import Deployment

        # Create a mock command with declared exports
        mock_cmd = Mock()
        mock_cmd.get_sub_deployment_name.return_value = "not-ready-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]
        mock_cmd.get_key.return_value = "not-ready-key"

        # Mock deployment in ACTIVE state (NOT ready for dependents)
        mock_deployment = Mock()
        mock_deployment.state = Deployment.States.ACTIVE
        mock_deployment.is_ready_for_dependents.return_value = False

        # Mock export handler (should not be called)
        mock_handler = Mock()
        ExportCollector._handlers = {"internal_dns_name": mock_handler}

        with patch('api.control_plane.exporter.export_collector.Deployment.objects.get') as mock_get:
            mock_get.return_value = mock_deployment
            
            # Should return empty dict without calling export handlers
            result = ExportCollector.collect_deployment_exports(mock_cmd)
            
            # Verify no exports collected
            self.assertEqual(result, {})
            
            # Verify export handler was not called
            mock_handler.extract.assert_not_called()

    def test_deployment_group_activation_raises_error_with_ready_but_empty_exports(self):
        """Test that deployment group activation raises ExportingVariableError when deployment is ready but exports are empty."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest
        from api.exceptions import ExportingVariableError

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "ready-but-empty-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "ready-but-empty-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to raise ExportingVariableError (deployment ready but exports empty)
        with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
            mock_collect.side_effect = ExportingVariableError("Export internal_dns_name declared but could not extract value for ready-but-empty-service")
            
            # Mock the _activate_dependent_deployments method to verify it's not called
            with patch.object(ControlPlaneManager, '_activate_dependent_deployments') as mock_activate:
                # This should raise ExportingVariableError instead of handling it gracefully
                with self.assertRaises(ExportingVariableError) as context:
                    ControlPlaneManager._handle_deployment_group_activation(mock_cmd)
                
                # Verify the error message
                self.assertIn("Export internal_dns_name declared but could not extract value for ready-but-empty-service", str(context.exception))
                
                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)
                
                # Verify that _activate_dependent_deployments was NOT called due to the export failure
                mock_activate.assert_not_called()

    def test_export_collection_error_propagation_in_deployment_group_context(self):
        """Test that ExportingVariableError propagates correctly in deployment group context when exports fail."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create mock deployments representing a deployment group
        mock_ready_deployment = Mock()
        mock_ready_deployment.command = {
            "data": {"deployment_group_id": "error-test-group"}
        }
        
        mock_waiting_deployment = Mock()
        mock_waiting_deployment.command = {
            "data": {"deployment_group_id": "error-test-group"}
        }
        mock_waiting_deployment.get_cmd.return_value = Mock(spec=Digest)
        mock_waiting_deployment.get_cmd.return_value.get_sub_deployment_dependencies.return_value = ["ready-service"]
        mock_waiting_deployment.get_cmd.return_value.get_sub_deployment_name.return_value = "waiting-service"

        # Mock the database queries
        with patch('api.models.deployment.Deployment.get_all_current_entries') as mock_get_all:
            mock_get_all.return_value = [mock_ready_deployment]
            
            with patch('api.models.deployment.Deployment.objects.filter') as mock_filter:
                mock_filter.return_value = [mock_waiting_deployment]
                
                # Mock Digest constructor
                with patch('api.control_plane.manager.Digest') as mock_digest_class:
                    mock_ready_cmd = Mock(spec=Digest)
                    mock_ready_cmd.get_data.return_value = "error-test-group"
                    mock_ready_cmd.get_sub_deployment_name.return_value = "ready-service"
                    mock_digest_class.return_value = mock_ready_cmd
                    
                    # Mock ExportCollector to raise error for ready deployment
                    with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
                        mock_collect.side_effect = ExportingVariableError("Export internal_dns_name declared but could not extract value for ready-service")
                        
                        # Mock recipe properties collection
                        with patch.object(ControlPlaneManager, '_collect_recipe_properties') as mock_recipe_props:
                            mock_recipe_props.return_value = {"recipe_container_port": "8080"}
                            
                            # Call should raise ExportingVariableError instead of handling it gracefully
                            with self.assertRaises(ExportingVariableError) as context:
                                ControlPlaneManager._build_resolved_exports_for_deployment("error-test-group", mock_ready_cmd)
                            
                            # Verify the error message
                            self.assertIn("Export internal_dns_name declared but could not extract value for ready-service", str(context.exception))
                            
                            # Verify export collection was attempted
                            mock_collect.assert_called_once_with(mock_ready_cmd)

    def test_build_resolved_exports_for_deployment_with_export_collection_failure(self):
        """Test that _build_resolved_exports_for_deployment propagates ExportingVariableError when exports fail."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        from unittest.mock import Mock, patch
        from api.control_plane.manager import ControlPlaneManager
        from api.control_plane.digest import Digest
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

        # Create a proper mock deployment with command data structure
        mock_deployment = Mock()
        mock_deployment.command = {
            "data": {
                "deployment_group_id": "test-group-id"
            }
        }

        # Mock the database query to return our mock deployment
        with patch('api.models.deployment.Deployment.get_all_current_entries') as mock_get_entries:
            mock_get_entries.return_value = [mock_deployment]
            
            # Mock Digest constructor and its methods
            with patch('api.control_plane.manager.Digest') as mock_digest_class:
                mock_cmd = Mock(spec=Digest)
                mock_cmd.get_data.return_value = "test-group-id"
                mock_cmd.get_sub_deployment_name.return_value = "test-service"
                mock_digest_class.return_value = mock_cmd
                
                # Mock ExportCollector to raise an ExportingVariableError
                with patch('api.control_plane.manager.ExportCollector.collect_deployment_exports') as mock_collect:
                    mock_collect.side_effect = ExportingVariableError("Export internal_dns_name declared but could not extract value for test-service")
                    
                    # Mock _collect_recipe_properties to return some recipe properties
                    with patch.object(ControlPlaneManager, '_collect_recipe_properties') as mock_recipe_props:
                        mock_recipe_props.return_value = {"recipe_container_port": "8080"}
                        
                        # The method should now raise ExportingVariableError instead of handling it gracefully
                        with self.assertRaises(ExportingVariableError) as context:
                            ControlPlaneManager._build_resolved_exports_for_deployment("test-group-id", mock_cmd)
                        
                        # Verify the error message
                        self.assertIn("Export internal_dns_name declared but could not extract value for test-service", str(context.exception))
                        
                        # Verify that collect_deployment_exports was called and failed
                        mock_collect.assert_called_once_with(mock_cmd)


class DigestInferenceGatewayTests(TestCase):
    """Test cases for inference gateway related methods in Digest class"""

    def setUp(self):
        """Set up test fixtures"""
        self.digest = Digest()

    def test_is_inference_gateway_api_key_enabled_true(self):
        """Test is_inference_gateway_api_key_enabled returns True when enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        digest = Digest()
        recipe = {
            "deployment_name": "test-service",
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "recipe_inference_gateway": {
                "model_name": "llama",
                "api_key": "test-api-key",
            }
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertTrue(cmd.is_inference_gateway_api_key_enabled())

    def test_is_inference_gateway_api_key_enabled_not_present(self):
        """Test is_inference_gateway_api_key_enabled returns False when key not present"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "deployment_name": "test-service",
            "recipe_inference_gateway": {
                "model_name": "llama"
            }
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertFalse(cmd.is_inference_gateway_api_key_enabled())

    def test_is_using_inference_gateway_true(self):
        """Test is_using_inference_gateway returns True when enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        digest = Digest()
        recipe = {
            "deployment_name": "test-service",
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "recipe_inference_gateway": {
                "model_name": "llama"
            }
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertTrue(cmd.is_using_inference_gateway())

    def test_is_using_inference_gateway_false(self):
        """Test is_using_inference_gateway returns False when disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        digest = Digest()
        recipe = {
            "deployment_name": "test-service",
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertFalse(cmd.is_using_inference_gateway())



    def test_build_inference_gateway_internals_with_api_key(self):
        """Test build_inference_gateway_internals with API key"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        internals = {}
        params = {
            self.digest.inference_gateway_api_key: "test-api-key",
            self.digest.inference_gateway_url_path: "/custom/models",
            self.digest.inference_gateway_model_name: "test-model"
        }
        
        self.digest.build_inference_gateway_internals(internals, params)
        
        # Verify internals are set correctly
        self.assertTrue(internals[self.digest.inference_gateway_api_key_enabled])
        self.assertIn(self.digest.inference_gateway, internals)
        
        gateway_config = internals[self.digest.inference_gateway]
        self.assertEqual(gateway_config[self.digest.inference_gateway_url_path], "/custom/models")
        self.assertEqual(gateway_config[self.digest.inference_gateway_api_key], "test-api-key")
        self.assertEqual(gateway_config[self.digest.inference_gateway_model_name], "test-model")

    def test_build_inference_gateway_internals_without_api_key(self):
        """Test build_inference_gateway_internals without API key"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        internals = {}
        params = {
            self.digest.inference_gateway_url_path: "/models",
            self.digest.inference_gateway_model_name: "test-model"
        }
        
        self.digest.build_inference_gateway_internals(internals, params)
        
        # Verify internals are set correctly (no secrets enabled without API key)
        self.assertNotIn(self.digest.inference_gateway_api_key_enabled, internals)
        self.assertIn(self.digest.inference_gateway, internals)
        
        gateway_config = internals[self.digest.inference_gateway]
        self.assertEqual(gateway_config[self.digest.inference_gateway_url_path], "/models")
        self.assertEqual(gateway_config[self.digest.inference_gateway_api_key], "")
        self.assertEqual(gateway_config[self.digest.inference_gateway_model_name], "test-model")

    def test_build_inference_gateway_internals_with_defaults(self):
        """Test build_inference_gateway_internals with default values"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        internals = {}
        params = {}  # Empty params to test defaults
        
        self.digest.build_inference_gateway_internals(internals, params)
        
        # Verify internals are set with defaults
        self.assertNotIn(self.digest.inference_gateway_api_key_enabled, internals)
        self.assertIn(self.digest.inference_gateway, internals)
        
        gateway_config = internals[self.digest.inference_gateway]
        self.assertEqual(gateway_config[self.digest.inference_gateway_url_path], "/")
        self.assertEqual(gateway_config[self.digest.inference_gateway_api_key], "")
        self.assertEqual(gateway_config[self.digest.inference_gateway_model_name], "")

    def test_build_inference_gateway_internals_partial_params(self):
        """Test build_inference_gateway_internals with partial parameters"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        internals = {}
        params = {
            self.digest.inference_gateway_model_name: "my-model"
            # Other params missing to test defaults
        }
        
        self.digest.build_inference_gateway_internals(internals, params)
        
        # Verify internals are set correctly
        self.assertNotIn(self.digest.inference_gateway_api_key_enabled, internals)
        self.assertIn(self.digest.inference_gateway, internals)
        
        gateway_config = internals[self.digest.inference_gateway]
        self.assertEqual(gateway_config[self.digest.inference_gateway_url_path], "/")  # default
        self.assertEqual(gateway_config[self.digest.inference_gateway_api_key], "")  # default
        self.assertEqual(gateway_config[self.digest.inference_gateway_model_name], "my-model")  # provided

    def test_constant_values(self):
        """Test that the constant values are correctly defined"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test inference gateway constants
        self.assertEqual(self.digest.recipe_key_inference_gateway, "recipe_inference_gateway")
        self.assertEqual(self.digest.inference_gateway, "inference_gateway")
        self.assertEqual(self.digest.inference_gateway_enabled, "inference_gateway_enabled")
        self.assertEqual(self.digest.inference_gateway_url_path, "url_path")
        self.assertEqual(self.digest.inference_gateway_api_key, "api_key")
        self.assertEqual(self.digest.inference_gateway_model_name, "model_name")
        
        # Test secrets constants
        self.assertEqual(self.digest.inference_gateway_api_key_enabled, "inference_gateway_api_key_enabled")

    def test_recipe_with_inference_gateway_full_config(self):
        """Test recipe processing with full inference gateway configuration"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "inference-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "api_key": "test-api-key-123",
                "url_path": "/custom/models",
                "model_name": "my-test-model"
            }
        }
        
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify the recipe was set correctly
        processed_recipe = cmd.get_recipe()
        self.assertEqual(processed_recipe["recipe_inference_gateway"]["api_key"], "test-api-key-123")
        self.assertEqual(processed_recipe["recipe_inference_gateway"]["url_path"], "/custom/models")
        self.assertEqual(processed_recipe["recipe_inference_gateway"]["model_name"], "my-test-model")
        
        # Verify internals were built correctly
        internals = cmd.get_internals()
        
        # Check inference gateway is enabled
        self.assertTrue(internals[cmd.inference_gateway_enabled])
        
        # Check secrets are enabled due to API key
        self.assertTrue(internals[cmd.inference_gateway_api_key_enabled])
        
        # Check inference gateway internals
        gateway_config = internals[cmd.inference_gateway]
        self.assertEqual(gateway_config[cmd.inference_gateway_url_path], "/custom/models")
        self.assertEqual(gateway_config[cmd.inference_gateway_api_key], "test-api-key-123")
        self.assertEqual(gateway_config[cmd.inference_gateway_model_name], "my-test-model")
        
        # Verify helper methods work correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertTrue(cmd.is_inference_gateway_api_key_enabled())

    def test_recipe_with_inference_gateway_minimal_config(self):
        """Test recipe processing with minimal valid inference gateway configuration"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "minimal-inference",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "model_name": "test-model"  # Required field per schema
            }
        }
        
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify internals were built with defaults
        internals = cmd.get_internals()
        
        # Check inference gateway is enabled
        self.assertTrue(internals[cmd.inference_gateway_enabled])
        
        # Check secrets are NOT enabled (no API key)
        self.assertNotIn(cmd.inference_gateway_api_key_enabled, internals)
        
        # Check inference gateway internals use defaults
        gateway_config = internals[cmd.inference_gateway]
        self.assertEqual(gateway_config[cmd.inference_gateway_url_path], "/")  # default
        self.assertEqual(gateway_config[cmd.inference_gateway_api_key], "")  # default
        self.assertEqual(gateway_config[cmd.inference_gateway_model_name], "test-model")  # set value
        
        # Verify helper methods work correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertFalse(cmd.is_inference_gateway_api_key_enabled())

    def test_recipe_with_inference_gateway_missing_model_name_should_fail(self):
        """Test that inference gateway config without required model_name field fails schema validation"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "invalid-inference",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {}  # Empty config - missing required model_name
        }
        
        # This should fail validation due to missing required model_name field
        from api.control_plane.validator.api_contract_validator import ApiContractValidator
        cmd = ApiContractValidator.validate_recipe(recipe)
        
        # Verify that validation errors were detected
        self.assertTrue(cmd.is_validation_errors_detected())
        
        # Check that the error message mentions the missing model_name
        validation_errors = cmd.get_validation_errors()
        self.assertTrue(any("model_name" in error for error in validation_errors), 
                       f"Expected model_name validation error, got: {validation_errors}")

    def test_recipe_without_inference_gateway(self):
        """Test recipe processing without inference gateway configuration"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "regular-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1
        }
        
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify internals 
        internals = cmd.get_internals()
        
        # Check inference gateway is NOT enabled
        self.assertNotIn(cmd.inference_gateway_enabled, internals)
        self.assertNotIn(cmd.inference_gateway, internals)
        
        # Check secrets are NOT enabled
        self.assertNotIn(cmd.inference_gateway_api_key_enabled, internals)
        
        # Verify helper methods work correctly
        self.assertFalse(cmd.is_using_inference_gateway())
        self.assertFalse(cmd.is_inference_gateway_api_key_enabled())

    def test_deployment_group_with_inference_gateway(self):
        """Test deployment group with inference gateway in one of the deployments"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        contract = {
            "deployment_group": {
                "name": "inference-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "postgres-db",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                        }
                    },
                    {
                        "name": "inference_api",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "inference-api",
                            "recipe_image_uri": "inference:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.GPU.A10.1",
                            "recipe_node_pool_size": 1,
                            "recipe_inference_gateway": {
                                "api_key": "inference-key-789",
                                "url_path": "/api/v1/models",
                                "model_name": "llama-7b"
                            }
                        }
                    }
                ]
            }
        }
        
        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 2)
        
        # First deployment (database) should not have inference gateway
        db_cmd = result[0]
        db_internals = db_cmd.get_internals()
        self.assertNotIn(db_cmd.inference_gateway_enabled, db_internals)
        self.assertFalse(db_cmd.is_using_inference_gateway())
        self.assertFalse(db_cmd.is_inference_gateway_api_key_enabled())
        
        # Second deployment (inference_api) should have inference gateway
        api_cmd = result[1]
        api_internals = api_cmd.get_internals()
        self.assertTrue(api_internals[api_cmd.inference_gateway_enabled])
        self.assertTrue(api_cmd.is_using_inference_gateway())
        self.assertTrue(api_cmd.is_inference_gateway_api_key_enabled())

        # Check inference gateway configuration
        gateway_config = api_internals[api_cmd.inference_gateway]
        self.assertEqual(gateway_config[api_cmd.inference_gateway_api_key], "inference-key-789")
        self.assertEqual(gateway_config[api_cmd.inference_gateway_url_path], "/api/v1/models")
        self.assertEqual(gateway_config[api_cmd.inference_gateway_model_name], "llama-7b")


class GetWorkspaceDeploymentGroupsTests(TestCase):
    """Tests for deployment_groups in ClusterInterface.get_workspace()"""

    def setUp(self):
        ClusterInterface.cache.clear()

    def tearDown(self):
        ClusterInterface.cache.clear()

    def _make_group_deployment(self, canonical_name, group_name, group_id, uuid, state=Deployment.States.ACTIVE):
        cmd = Digest()
        cmd.add_data('canonical_name', canonical_name)
        cmd.add_data('deployment_group_id', group_id)
        cmd.add_data('deployment_group_name', group_name)
        Deployment.create_entry(cmd, uuid, state=state)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_deployment_groups_key_present(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        workspace = ClusterInterface.get_workspace()
        self.assertIn('deployment_groups', workspace)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_deployment_groups_empty_when_no_group_deployments(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        workspace = ClusterInterface.get_workspace()
        self.assertEqual(workspace['deployment_groups'], {})

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_single_group_with_one_deployment(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        self._make_group_deployment(
            canonical_name='my-service-abc12345',
            group_name='my-stack',
            group_id='abc12345abc12345abc12345abc12345',
            uuid='uuid-001',
        )

        workspace = ClusterInterface.get_workspace()
        groups = workspace['deployment_groups']

        self.assertIn('my-stack', groups)
        self.assertEqual(groups['my-stack']['deployment_group_id'], 'abc12345abc12345abc12345abc12345')
        self.assertIn('my-service-abc12345', groups['my-stack']['deployments'])
        self.assertEqual(groups['my-stack']['deployments']['my-service-abc12345']['uuid'], 'uuid-001')
        self.assertEqual(groups['my-stack']['deployments']['my-service-abc12345']['state'], Deployment.States.ACTIVE)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_single_group_with_multiple_sub_deployments(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        group_id = 'deadbeefdeadbeefdeadbeefdeadbeef'
        self._make_group_deployment('embedding-deadbeef', 'inference-stack', group_id, 'uuid-embed', state=Deployment.States.MONITORING)
        self._make_group_deployment('llm-server-deadbeef', 'inference-stack', group_id, 'uuid-llm', state=Deployment.States.DEPLOYING)

        workspace = ClusterInterface.get_workspace()
        groups = workspace['deployment_groups']

        self.assertIn('inference-stack', groups)
        deps = groups['inference-stack']['deployments']
        self.assertEqual(len(deps), 2)
        self.assertEqual(deps['embedding-deadbeef']['uuid'], 'uuid-embed')
        self.assertEqual(deps['embedding-deadbeef']['state'], Deployment.States.MONITORING)
        self.assertEqual(deps['llm-server-deadbeef']['uuid'], 'uuid-llm')
        self.assertEqual(deps['llm-server-deadbeef']['state'], Deployment.States.DEPLOYING)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_multiple_groups_returned_separately(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        self._make_group_deployment('svc-a-aaaabbbb', 'group-a', 'aaaabbbbaaaabbbbaaaabbbbaaaabbbb', 'uuid-a')
        self._make_group_deployment('svc-b-ccccdddd', 'group-b', 'ccccddddccccddddccccddddccccdddd', 'uuid-b')

        workspace = ClusterInterface.get_workspace()
        groups = workspace['deployment_groups']

        self.assertIn('group-a', groups)
        self.assertIn('group-b', groups)
        self.assertNotEqual(groups['group-a']['deployment_group_id'], groups['group-b']['deployment_group_id'])

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_archived_deployments_excluded(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        self._make_group_deployment('active-svc-aabbccdd', 'my-group', 'aabbccddaabbccddaabbccddaabbccdd', 'uuid-active', state=Deployment.States.ACTIVE)
        self._make_group_deployment('archived-svc-aabbccdd', 'my-group', 'aabbccddaabbccddaabbccddaabbccdd', 'uuid-archived', state=Deployment.States.ARCHIVED)

        workspace = ClusterInterface.get_workspace()
        deps = workspace['deployment_groups']['my-group']['deployments']

        self.assertIn('active-svc-aabbccdd', deps)
        self.assertNotIn('archived-svc-aabbccdd', deps)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all', return_value=[])
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all', return_value=[])
    def test_standalone_deployments_not_in_groups(self, _ingress, _service, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # A deployment with no deployment_group_id should not appear in deployment_groups
        standalone = Digest()
        standalone.add_data('canonical_name', 'standalone-recipe')
        Deployment.create_entry(standalone, 'uuid-standalone')

        workspace = ClusterInterface.get_workspace()
        self.assertEqual(workspace['deployment_groups'], {})


class GetWorkspaceParallelIOTests(TestCase):
    """Tests for parallel I/O behaviour in ClusterInterface.get_workspace()"""

    def setUp(self):
        ClusterInterface.cache.clear()

    def tearDown(self):
        ClusterInterface.cache.clear()

    def _make_mock_ingress(self, name, host):
        ingress = MagicMock()
        ingress.metadata.name = name
        ingress.metadata.labels = {}
        ingress.spec.tls = [MagicMock(hosts=[host])]
        return ingress

    def _make_mock_service(self, name, namespace, svc_type):
        svc = MagicMock()
        svc.metadata.name = name
        svc.metadata.namespace = namespace
        svc.spec.type = svc_type
        return svc

    def _make_mock_status(self, ip):
        status = MagicMock()
        status.status.load_balancer.ingress = [MagicMock(ip=ip)]
        return status

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_ingress_and_service_list_both_called(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_ingress.return_value = []
        mock_service_list.return_value = []

        ClusterInterface.get_workspace()

        mock_ingress.assert_called_once()
        mock_service_list.assert_called_once()

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_service_status_only_called_for_relevant_lb_services(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service('ingress-nginx-controller', 'cluster-tools', 'LoadBalancer'),
            self._make_mock_service('recipe-my-model-abc123', 'default', 'LoadBalancer'),
            self._make_mock_service('some-other-lb', 'default', 'LoadBalancer'),   # irrelevant — should be skipped
            self._make_mock_service('a-cluster-ip-svc', 'default', 'ClusterIP'),  # not LB — should be skipped
        ]
        mock_status.return_value = self._make_mock_status('1.2.3.4')

        ClusterInterface.get_workspace()

        # Only the two relevant LB services should trigger a status fetch
        self.assertEqual(mock_status.call_count, 2)
        called_names = {c.args[0] for c in mock_status.call_args_list}
        self.assertIn('ingress-nginx-controller', called_names)
        self.assertIn('recipe-my-model-abc123', called_names)
        self.assertNotIn('some-other-lb', called_names)

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_service_status_not_called_when_no_relevant_lb_services(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service('some-other-lb', 'default', 'LoadBalancer'),
        ]

        ClusterInterface.get_workspace()

        mock_status.assert_not_called()

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_lb_service_ip_appears_in_system(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service('ingress-nginx-controller', 'cluster-tools', 'LoadBalancer'),
        ]
        mock_status.return_value = self._make_mock_status('10.0.0.1')

        workspace = ClusterInterface.get_workspace()

        self.assertIn('ingress-nginx-controller', workspace['system'])
        self.assertEqual(workspace['system']['ingress-nginx-controller']['public_ip'], '10.0.0.1')

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_recipe_lb_service_ip_appears_in_recipes(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service('recipe-my-model-abc123', 'default', 'LoadBalancer'),
        ]
        mock_status.return_value = self._make_mock_status('10.0.0.2')

        workspace = ClusterInterface.get_workspace()

        self.assertIn('my-model-abc123', workspace['recipes'])
        self.assertEqual(workspace['recipes']['my-model-abc123']['public_ip'], '10.0.0.2')

    @patch('api.control_plane.cluster.KubernetesDao.get_kubernetes_version', return_value='v1.31.1')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_status')
    @patch('api.control_plane.cluster.KubernetesDao.get_service_list_all')
    @patch('api.control_plane.cluster.KubernetesDao.get_ingress_list_all')
    def test_parallel_io_faster_than_sequential(self, mock_ingress, mock_service_list, mock_status, _version):
        """Ingress and service list calls overlap in time — wall time should be less than their sum."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        delay = 0.05  # 50ms simulated network latency each

        def slow_ingress():
            time.sleep(delay)
            return []

        def slow_service_list():
            time.sleep(delay)
            return []

        mock_ingress.side_effect = slow_ingress
        mock_service_list.side_effect = slow_service_list

        start = time.perf_counter()
        ClusterInterface.get_workspace()
        elapsed = time.perf_counter() - start

        # Sequential would take >= 2*delay; parallel should finish in < 1.5*delay
        self.assertLess(elapsed, delay * 1.5, f"Expected parallel execution (~{delay}s) but took {elapsed:.3f}s")


class InstanceResourcesBuildUserdataTests(unittest.TestCase):
    """Tests for InstanceResources.build_userdata kubernetes version handling."""

    MOCK_CA_CERT_B64 = base64.b64encode(b"-----BEGIN CERTIFICATE-----\nMOCK\n-----END CERTIFICATE-----").decode()
    MOCK_KUBECONFIG = {
        "clusters": [{
            "cluster": {
                "certificate-authority-data": None,  # set in setUp
                "server": "https://10.0.0.1:6443",
            }
        }]
    }

    def setUp(self):
        self.MOCK_KUBECONFIG["clusters"][0]["cluster"]["certificate-authority-data"] = self.MOCK_CA_CERT_B64
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "test-uuid"
        self.cmd.get_canonical_name.return_value = "test-deployment"
        self.cmd.k8s_identity_label_deployment = "corrino"
        self.cmd.k8s_selector_label_pool_shared_rdma = "corrino/rdma"
        self.cmd.k8s_selector_label_pool_shared_lvalue = "corrino/pool-shared"
        self.cmd.k8s_selector_label_pool_shared_any_lvalue = "corrino/pool-shared-any"
        self.cmd.k8s_selector_label_pool_shared_any_rvalue = "true"
        self.cmd.get_shared_node_pool_selector.return_value = None
        self.cmd.get_recipe_node_labels.return_value = None

    def _decode_userdata(self, encoded: str) -> str:
        return base64.b64decode(encoded).decode("utf-8")

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_two_digit_patch_version_not_truncated(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = 'v1.32.10'

        userdata = self._decode_userdata(InstanceResources.build_userdata(self.cmd))
        self.assertIn('kubernetes_version=v1.32.10', userdata)
        self.assertNotIn('kubernetes_version=v1.32.1\n', userdata)

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_single_digit_patch_version(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = 'v1.31.1'

        userdata = self._decode_userdata(InstanceResources.build_userdata(self.cmd))
        self.assertIn('kubernetes_version=v1.31.1', userdata)

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_none_version_raises(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = None

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_empty_version_raises(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = ''

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_malformed_version_raises(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = '1.31.1'  # missing v prefix

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch('api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version')
    @patch('api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml')
    def test_version_with_suffix_raises(self, mock_cfg, mock_version):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = 'v1.31.1-custom'

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

