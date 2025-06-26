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
        self.assertFalse(result[0].is_deployment_group_component())

    def test_empty_deployment_groups(self):
        """Test deployment groups with empty components list."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": []
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_single_component_deployment_group(self):
        """Test deployment group with single component."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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
                    "exports": {
                        "db_url": "{{this.service_endpoint}}"
                    }
                }
            ]
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
        
        component = result[0]
        self.assertTrue(component.is_deployment_group_component())
        self.assertEqual(component.get_component_name(), "database")
        self.assertEqual(component.get_canonical_name(), "my-database")
        self.assertEqual(component.get_component_exports(), {"db_url": "{{this.service_endpoint}}"})
        self.assertEqual(component.get_component_imports(), {})
        self.assertEqual(component.get_component_dependencies(), [])

    def test_multi_component_linear_dependencies(self):
        """Test deployment group with linear dependency chain: A -> B -> C."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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
                    "exports": {
                        "db_url": "{{this.service_endpoint}}"
                    }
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
                    "imports": {
                        "DATABASE_URL": "{{database.db_url}}"
                    },
                    "exports": {
                        "api_url": "{{this.service_endpoint}}"
                    }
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
                        "recipe_node_pool_size": 1
                    },
                    "imports": {
                        "API_URL": "{{api.api_url}}"
                    }
                }
            ]
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Check order: database, api, frontend
        self.assertEqual(result[0].get_component_name(), "database")
        self.assertEqual(result[1].get_component_name(), "api")
        self.assertEqual(result[2].get_component_name(), "frontend")
        
        # Verify metadata
        self.assertEqual(result[0].get_component_dependencies(), [])
        self.assertEqual(result[1].get_component_dependencies(), ["database"])
        self.assertEqual(result[2].get_component_dependencies(), ["api"])

    def test_multi_component_diamond_dependencies(self):
        """Test deployment group with diamond dependency: A -> B,C -> D."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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
                    "exports": {
                        "db_url": "{{this.service_endpoint}}"
                    }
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
                    "imports": {
                        "DATABASE_URL": "{{database.db_url}}"
                    },
                    "exports": {
                        "api_url": "{{this.service_endpoint}}"
                    }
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
                    },
                    "imports": {
                        "DATABASE_URL": "{{database.db_url}}"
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
                        "recipe_node_pool_size": 1
                    },
                    "imports": {
                        "API_URL": "{{api.api_url}}"
                    }
                }
            ]
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 4)
        
        # Check that database comes first
        self.assertEqual(result[0].get_component_name(), "database")
        
        # Check that api and worker come after database but before monitor
        component_names = [r.get_component_name() for r in result]
        db_index = component_names.index("database")
        api_index = component_names.index("api")
        worker_index = component_names.index("worker")
        monitor_index = component_names.index("monitor")
        
        self.assertTrue(db_index < api_index)
        self.assertTrue(db_index < worker_index)
        self.assertTrue(api_index < monitor_index)
        self.assertTrue(worker_index < monitor_index)

    def test_circular_dependency_detection(self):
        """Test that circular dependencies are detected and raise an error."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("Failed to resolve dependencies", str(context.exception))

    def test_missing_dependency_detection(self):
        """Test that missing dependencies are detected."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        # TopologicalSorter raises ValueError with the missing dependency name
        self.assertTrue("nonexistent_service" in str(context.exception) or 
                       "Failed to resolve dependencies" in str(context.exception))

    def test_missing_deployment_name_in_recipe(self):
        """Test that missing deployment_name in component recipe raises an error."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
                {
                    "name": "service_a",
                    "recipe": {
                        "recipe_mode": "service"
                        # Missing deployment_name
                    }
                }
            ]
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_complex_imports_and_exports_metadata(self):
        """Test that complex import/export metadata is stored correctly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
                {
                    "name": "database",
                    "recipe": {
                        "recipe_mode": "service",
                        "deployment_name": "my-database",
                        "recipe_image_uri": "postgres:13"
                    },
                    "exports": {
                        "db_url": "{{this.service_endpoint}}"
                    }
                },
                {
                    "name": "cache",
                    "recipe": {
                        "recipe_mode": "service",
                        "deployment_name": "my-cache",
                        "recipe_image_uri": "redis:latest"
                    },
                    "exports": {
                        "cache_url": "{{this.service_endpoint}}"
                    }
                },
                {
                    "name": "api",
                    "depends_on": ["database", "cache"],
                    "recipe": {
                        "recipe_mode": "service",
                        "deployment_name": "my-api",
                        "recipe_image_uri": "api:latest"
                    },
                    "imports": {
                        "DATABASE_URL": "{{database.db_url}}",
                        "DATABASE_PORT": "{{database.db_port}}",
                        "CACHE_URL": "{{cache.cache_url}}"
                    },
                    "exports": {
                        "api_endpoint": "{{this.service_endpoint}}"
                    }
                }
            ]
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Find components by name
        components = {r.get_component_name(): r for r in result}
        
        # Check database exports
        db_exports = components["database"].get_component_exports()
        self.assertEqual(db_exports, {
            "db_url": "{{this.service_endpoint}}"
        })
        
        # Check cache exports
        cache_exports = components["cache"].get_component_exports()
        self.assertEqual(cache_exports, {"cache_url": "{{this.service_endpoint}}"})
        
        # Check API imports and exports
        api_imports = components["api"].get_component_imports()
        self.assertEqual(api_imports, {
            "DATABASE_URL": "{{database.db_url}}",
            "DATABASE_PORT": "{{database.db_port}}",
            "CACHE_URL": "{{cache.cache_url}}"
        })
        api_exports = components["api"].get_component_exports()
        self.assertEqual(api_exports, {"api_endpoint": "{{this.service_endpoint}}"})

    def test_mixed_recipe_modes(self):
        """Test deployment group with mixed recipe modes (service, job, etc.)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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
                    }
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
                        "recipe_node_pool_size": 1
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

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # Check that all components are processed and have correct modes
        modes = [r.get_recipe_mode() for r in result]
        self.assertIn("service", modes)
        self.assertIn("job", modes)

    def test_component_without_dependencies_or_imports_exports(self):
        """Test component with minimal configuration (no deps, imports, or exports)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 1)
        component = result[0]
        
        self.assertEqual(component.get_component_name(), "standalone")
        self.assertEqual(component.get_component_dependencies(), [])
        self.assertEqual(component.get_component_imports(), {})
        self.assertEqual(component.get_component_exports(), {})
        self.assertTrue(component.is_deployment_group_component())

    def test_duplicate_component_names(self):
        """Test that deployment group handles duplicate component names properly."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        # The second component should overwrite the first in the component_map
        # This is expected behavior based on dict behavior
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].get_canonical_name(), "service-2")

    def test_internal_template_properties_are_generated(self):
        """Test that internal template properties are generated for each component."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        component = result[0]
        internals = component.get_internals()
        
        # Check that internal template properties were generated
        self.assertIsNotNone(internals)
        self.assertEqual(internals['canonical_name'], 'test-service')
        self.assertEqual(internals['recipe_service_name'], 'recipe-test-service')
        self.assertIn('image_pull_secrets_name', internals)
        self.assertIn('image_registry_base_uri', internals)

    def test_empty_recipe_in_component(self):
        """Test component with empty recipe object."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
                {
                    "name": "empty_recipe",
                    "recipe": {}
                }
            ]
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)
        
        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_parallel_deployable_components(self):
        """Test components that can be deployed in parallel (no dependencies between them)."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 3)
        
        # All components should have no dependencies
        for component in result:
            self.assertEqual(component.get_component_dependencies(), [])
            self.assertTrue(component.is_deployment_group_component())

    def test_new_import_export_syntax(self):
        """Test the new syntax: exports as arrays, imports using ${component.export} in args and env."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        contract = {
            "deployment_groups": [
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
                    },
                    "imports": {
                        "VDB_URL": "vector-db.service_url"
                    }
                }
            ]
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 2)
        
        # Find components by name
        components = {r.get_component_name(): r for r in result}
        
        # Check vector-db exports (should be simple array)
        vdb_exports = components["vector-db"].get_component_exports()
        self.assertEqual(vdb_exports, ["service_url"])
        
        # Check embedder imports
        embedder_imports = components["embedder"].get_component_imports()
        self.assertEqual(embedder_imports, {"VDB_URL": "vector-db.service_url"})
        
        # Check that recipe contains the placeholders (will be resolved at deployment time)
        embedder_recipe = components["embedder"].get_recipe()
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
        """Test that ${component.export} placeholders are resolved correctly."""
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
        """Test that ${component.export} placeholders work in any string field."""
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


@skip('skip / InvalidRecipeOutputObjectStorageTests')
class InvalidRecipeOutputObjectStorageTests(TestCase):
    """
    Placeholder test class.
    """
    pass



