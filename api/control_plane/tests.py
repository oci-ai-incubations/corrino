# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import base64
import logging
import time
import unittest
from unittest import skip, skipIf
from unittest.mock import MagicMock, Mock, patch

from django.conf import settings
from django.test import TestCase

from api.control_plane.cluster import ClusterInterface
from api.control_plane.cluster_interface.availability_domains import AvailabilityDomainCoordinator
from api.control_plane.cluster_interface.cluster_autoscaler import ClusterAutoscalerAddon
from api.control_plane.cluster_interface.compute_images import ComputeImageSelector
from api.control_plane.cluster_interface.instance_resources import InstanceResources
from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest
from api.control_plane.validator import ApiContractValidator
from api.exceptions import ControlPlaneError
from api.models.deployment import Deployment
from api.sdk.oci_dao import OciObjectStorageDao
from utils import JsonUtil
from utils.utils_file import FileUtil

logger = logging.getLogger("control")


# @skip('skip / aComputeInterfaceTests')
class ComputeInterfaceTests(TestCase):
    @skip("skip /")
    def test_gpu_shape_availability_report(self):
        """
        Test retrieval of capacity report for a region
        """

        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        records = ComputeInterface.get_gpu_shape_availability_report()
        self.assertIsNotNone(records)

    @skip("skip /")
    def test_specific_shape_availability_report(self):
        """
        Test retrieval of capacity report for a given shape
        """

        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        shape_name = "VM.Standard1.2"
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = "VM.GPU.A10.1"
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = "BM.GPU.MI300X.8"
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)

        shape_name = "BM.GPU.H100.8"
        records = ComputeInterface.get_shape_availability_report(shape_name)
        self.assertIsNotNone(records)


# @skip('skip / DigestTests')
class DigestTests(TestCase):
    """ """

    def test_canonical_name_generation(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()

        digest.set_canonical_name("HELLO this is a test")
        self.assertEqual("hello-this-is-a-test", digest.get_canonical_name())

        digest.set_canonical_name("--doing something     ")
        self.assertEqual("doing-something", digest.get_canonical_name())

        #  test max length
        digest.set_canonical_name("123456789012345678901234567890123456789")
        self.assertEqual(Digest.canonical_name_max_length, len(digest.get_canonical_name()))

        digest.set_canonical_name("!@#$%^&*() doing something  -[]{}")
        self.assertEqual("doing-something", digest.get_canonical_name())

        digest.set_canonical_name("Recipe A-1.3")
        self.assertEqual("recipe-a-1-3", digest.get_canonical_name())

    def test_property_archival(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        digest.add_data("foo", 12345)
        digest.add_data("bar", "ok")
        digest.add_data("baz", {"this": "works"})

        digest.archive_property("baz")
        archives = digest.get_archived_properties()
        self.assertEqual(archives[0]["baz"], {"this": "works"})
        self.assertIsNone(digest.get_data("baz"))


@skip("skip / ExampleValidationTest")
class ExampleValidationTest(TestCase):
    """
    This test class is skipped because it required that example buckets exist which is problematic.
    """

    def test_valid_payload_examples(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        directory = settings.CP_JSON_SCHEMA_DIR + "payload_examples/"
        filenames = FileUtil.list_files_in_directory(directory, include_full_path=True)

        for filename in filenames:
            validator = ApiContractValidator()
            cmd = validator.validate_recipe(JsonUtil.load_from_file(filename))
            errors = cmd.get_validation_errors()
            self.assertEqual(errors, None, msg=filename)


@skip("skip / GpuValidationTest")
class GpuValidationTest(TestCase):
    # @skip('skip')
    def test_invalid_recipe_missing_ephemeral(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

    @skip("skip")
    def test_invalid_recipe_missing_gpu_count(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {}  # very much invalid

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


@skip("skip / ArchitectureValidationTests")
class ArchitectureValidationTests(TestCase):
    @skip("skip / test_invalid_recipe_wrong_architecture")
    def test_invalid_recipe_wrong_architecture(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

    @skip("skip / test_invalid_recipe_missing_arm64_architecture")
    def test_invalid_recipe_missing_arm64_architecture(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            "recipe_flex_shape_memory_size_in_gbs": 100,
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": 50,
                }
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
    def test_invalid_not_enough_gpus(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": 50,
                }
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        #  expecting 1 error
        errors = cmd.get_validation_errors()
        self.assertEqual(len(errors), 1, msg=errors)

    # @skip('skip /')
    @skipIf(
        not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED,
        "Test counts errors from ShapeValidator/DedicatedNodePoolValidator which are skipped when OCI lookups are disabled",
    )
    def test_invalid_bucket_not_accessible(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": -50,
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
    @skipIf(
        not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED,
        "Test counts errors from ShapeValidator/DedicatedNodePoolValidator which are skipped when OCI lookups are disabled",
    )
    def test_invalid_overlapping_mount_locations(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {
            "recipe_id": "example",
            "recipe_mode": "service",
            "deployment_name": "Nvidia VLLM A10.1",
            "recipe_image_uri": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "output_object_storage": [
                {"bucket_name": "not-found-1", "mount_location": "/overlapping", "volume_size_in_gbs": 50}
            ],
            "input_object_storage": [
                {"bucket_name": "not-found-2", "mount_location": "/overlapping", "volume_size_in_gbs": 50}
            ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": 50,
                }
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

        # validator = RecipeValidator(recipe)
        # self.assertTrue(validator.validate().is_valid())

    @skip("skip / this needs a valid par")
    def test_valid_recipe_input_object_storage_using_par(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"par": par, "mount_location": "/input/models", "volume_size_in_gbs": 50, "include": [".out"]}
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertFalse(cmd.is_validation_errors_detected(), msg=errors)

    def test_invalid_recipe_input_object_storage_using_par(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"par": par, "mount_location": "/input/models", "volume_size_in_gbs": 50, "include": ".out"}
            ],
        }

        validator = ApiContractValidator()
        cmd = validator.validate_recipe(recipe=recipe)
        errors = cmd.get_validation_errors()
        self.assertTrue(cmd.is_validation_errors_detected(), msg=errors)

    @skipIf(settings.DEVELOPER_MODE, "Skipping test in developer mode")
    def test_valid_recipe_output_object_storage(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": 50,
                }
            ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {
            "recipe_id": "single-test",
            "recipe_mode": "service",
            "deployment_name": "single-service",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {"deployment_group": {"name": "empty-group", "deployments": []}}

        digest = Digest()
        result = digest.accept_contract_recipe(contract)

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_single_sub_deployment_deployment_group(self):
        """Test deployment group with single sub_deployment."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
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
                            "recipe_container_env": [{"key": "DATABASE_URL", "value": "${database.internal_dns_name}"}],
                        },
                        "exports": ["service_url"],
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
                            "recipe_container_env": [{"key": "API_URL", "value": "${api.service_url}"}],
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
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
                        },
                        "exports": ["service_url"],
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
                            "recipe_node_pool_size": 1,
                        },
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
                            "recipe_container_env": [{"key": "API_URL", "value": "${api.service_url}"}],
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "circular-test",
                "deployments": [
                    {
                        "name": "service_a",
                        "depends_on": ["service_b"],
                        "recipe": {"recipe_mode": "service", "deployment_name": "service-a"},
                    },
                    {
                        "name": "service_b",
                        "depends_on": ["service_a"],
                        "recipe": {"recipe_mode": "service", "deployment_name": "service-b"},
                    },
                ],
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)

        self.assertIn("Failed to resolve dependencies", str(context.exception))

    def test_missing_dependency_detection(self):
        """Test that missing dependencies are detected."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "missing-dep-test",
                "deployments": [
                    {
                        "name": "api",
                        "depends_on": ["nonexistent_service"],
                        "recipe": {"recipe_mode": "service", "deployment_name": "my-api"},
                    }
                ],
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)

        # TopologicalSorter raises ValueError with the missing dependency name
        self.assertTrue(
            "nonexistent_service" in str(context.exception)
            or "Failed to resolve dependencies" in str(context.exception)
        )

    def test_missing_deployment_name_in_recipe(self):
        """Test that missing deployment_name in sub_deployment recipe raises an error."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "missing-name-test",
                "deployments": [
                    {
                        "name": "service_a",
                        "recipe": {
                            "recipe_mode": "service"
                            # Missing deployment_name
                        },
                    }
                ],
            }
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)

        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_complex_exports_metadata(self):
        """Test that complex export metadata is stored correctly."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "complex-exports",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-database",
                            "recipe_image_uri": "postgres:13",
                        },
                        "exports": ["internal_dns_name"],
                    },
                    {
                        "name": "cache",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-cache",
                            "recipe_image_uri": "redis:latest",
                        },
                        "exports": ["internal_dns_name"],
                    },
                    {
                        "name": "api",
                        "depends_on": ["database", "cache"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-api",
                            "recipe_image_uri": "api:latest",
                        },
                        "exports": ["service_url"],
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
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
                            "recipe_container_env": [{"key": "DATABASE_URL", "value": "${database.internal_dns_name}"}],
                        },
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
                            "recipe_node_pool_size": 1,
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "duplicate-names",
                "deployments": [
                    {
                        "name": "service",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-1",
                            "recipe_image_uri": "service:v1",
                        },
                    },
                    {
                        "name": "service",  # Duplicate name
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-2",
                            "recipe_image_uri": "service:v2",
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                    }
                ],
            }
        }

        digest = Digest()
        result = digest.accept_contract_recipe(contract)

        sub_deployment = result[0]
        internals = sub_deployment.get_internals()

        # Check that internal template properties were generated
        self.assertIsNotNone(internals)
        canonical_name = internals["canonical_name"]
        self.assertIn("test-service", canonical_name, f"Expected test-service in canonical name, got: {canonical_name}")
        self.assertIn("recipe-test-service", internals["recipe_service_name"])
        self.assertIn("image_pull_secrets_name", internals)
        self.assertIn("image_registry_base_uri", internals)

    def test_empty_recipe_in_sub_deployment(self):
        """Test sub_deployment with empty recipe object."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {"name": "empty-recipe-test", "deployments": [{"name": "empty_recipe", "recipe": {}}]}
        }

        digest = Digest()
        with self.assertRaises(Exception) as context:
            digest.accept_contract_recipe(contract)

        self.assertIn("missing required key 'deployment_name'", str(context.exception))

    def test_parallel_deployable_sub_deployments(self):
        """Test sub_deployments that can be deployed in parallel (no dependencies between them)."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "parallel-group",
                "deployments": [
                    {
                        "name": "service_a",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-a",
                            "recipe_image_uri": "service-a:latest",
                        },
                    },
                    {
                        "name": "service_b",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-b",
                            "recipe_image_uri": "service-b:latest",
                        },
                    },
                    {
                        "name": "service_c",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-c",
                            "recipe_image_uri": "service-c:latest",
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["service_url"],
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
                            "recipe_container_command_args": ["--vector-db-endpoint", "${vector-db.service_url}"],
                            "recipe_container_env": [{"key": "VDB_URL", "value": "${vector-db.service_url}"}],
                        },
                    },
                ],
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
        self.assertEqual(
            embedder_recipe["recipe_container_command_args"], ["--vector-db-endpoint", "${vector-db.service_url}"]
        )

        self.assertIn("recipe_container_env", embedder_recipe)
        self.assertEqual(
            embedder_recipe["recipe_container_env"], [{"key": "VDB_URL", "value": "${vector-db.service_url}"}]
        )

    def test_placeholder_resolution(self):
        """Test that ${sub_deployment.export} placeholders are resolved correctly."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Create a digest with placeholders
        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_command_args": ["--db-url", "${database.endpoint}", "--cache-url", "${cache.url}"],
            "recipe_container_env": [
                {"key": "DB_URL", "value": "${database.endpoint}"},
                {"key": "CACHE_URL", "value": "${cache.url}"},
                {"key": "STATIC_VAL", "value": "unchanged"},
            ],
        }

        digest.set_recipe(recipe)

        # Mock resolved exports
        resolved_exports = {"database": {"endpoint": "http://db:5432"}, "cache": {"url": "redis://cache:6379"}}

        # Resolve placeholders
        digest.resolve_recipe_placeholders(resolved_exports)

        # Check that placeholders were resolved
        updated_recipe = digest.get_recipe()

        self.assertEqual(
            updated_recipe["recipe_container_command_args"],
            ["--db-url", "http://db:5432", "--cache-url", "redis://cache:6379"],
        )

        self.assertEqual(
            updated_recipe["recipe_container_env"],
            [
                {"key": "DB_URL", "value": "http://db:5432"},
                {"key": "CACHE_URL", "value": "redis://cache:6379"},
                {"key": "STATIC_VAL", "value": "unchanged"},
            ],
        )

    def test_placeholder_resolution_any_field(self):
        """Test that ${sub_deployment.export} placeholders work in any string field."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-service",
            "recipe_image_uri": "registry.com/${config.version}/myapp",
            "recipe_container_port": "${service.port}",
            "recipe_container_command": ["start", "${service.mode}"],
            "recipe_container_command_args": ["--endpoint", "${api.url}"],
            "recipe_container_env": [{"key": "API_URL", "value": "${api.url}"}],
            "nested_object": {"some_field": "${config.value}", "another_field": "static"},
        }

        digest.set_recipe(recipe)

        resolved_exports = {
            "config": {"version": "v1.2.3", "value": "resolved"},
            "service": {"port": "8080", "mode": "production"},
            "api": {"url": "https://api.example.com"},
        }

        digest.resolve_recipe_placeholders(resolved_exports)

        updated_recipe = digest.get_recipe()

        # Verify placeholders resolved in all fields
        self.assertEqual(updated_recipe["recipe_image_uri"], "registry.com/v1.2.3/myapp")
        self.assertEqual(updated_recipe["recipe_container_port"], "8080")
        self.assertEqual(updated_recipe["recipe_container_command"], ["start", "production"])
        self.assertEqual(updated_recipe["recipe_container_command_args"], ["--endpoint", "https://api.example.com"])
        self.assertEqual(
            updated_recipe["recipe_container_env"], [{"key": "API_URL", "value": "https://api.example.com"}]
        )
        self.assertEqual(updated_recipe["nested_object"], {"some_field": "resolved", "another_field": "static"})

    def test_deployment_group_id_generation(self):
        """Test that deployment group ID is generated and used for uniqueness."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "test-id-generation",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "my-service",
                            "recipe_image_uri": "test:latest",
                        },
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Test single recipe (not deployment group)
        single_recipe = {"recipe_mode": "service", "deployment_name": "single-service"}

        digest = Digest()
        digest.set_recipe(single_recipe)
        self.assertFalse(digest.is_deployment_group())

        # Test deployment group recipe
        deployment_group_recipe = {"deployment_group": {"name": "test-group", "deployments": []}}

        digest.set_recipe(deployment_group_recipe)
        self.assertTrue(digest.is_deployment_group())

    def test_deployment_group_metadata_preservation(self):
        """Test that deployment group metadata is preserved correctly."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "metadata-test",
                "deployments": [
                    {
                        "name": "service1",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-one",
                            "recipe_image_uri": "test:latest",
                        },
                        "exports": ["internal_dns_name", "service_url"],
                    },
                    {
                        "name": "service2",
                        "depends_on": ["service1"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "service-two",
                            "recipe_image_uri": "test:latest",
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        contract = {
            "deployment_group": {
                "name": "copy-test",
                "deployments": [
                    {
                        "name": "original",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "original-service",
                            "recipe_image_uri": "test:latest",
                        },
                        "exports": ["internal_dns_name"],
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        contract = {"deployment_group": {"name": "empty-deployments", "deployments": []}}

        result = digest.accept_contract_recipe(contract)
        self.assertEqual(len(result), 0)

    def test_multiple_export_types(self):
        """Test deployment with multiple export types."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_container_port": "8080",
                        },
                        "exports": ["internal_dns_name", "service_url"],
                    }
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_container_port": "5432",
                        },
                        "exports": ["internal_dns_name"],
                    },
                    {
                        "name": "chroma",
                        "recipe": {
                            "recipe_id": "chromadb",
                            "deployment_name": "chroma",
                            "recipe_mode": "service",
                            "recipe_image_uri": "chromadb/chroma:latest",
                            "recipe_container_port": "8000",
                        },
                        "exports": ["internal_dns_name"],
                    },
                    {
                        "name": "vllm",
                        "recipe": {
                            "recipe_id": "llm_inference",
                            "deployment_name": "vllm",
                            "recipe_mode": "service",
                            "recipe_image_uri": "vllm:latest",
                            "recipe_container_port": "8000",
                        },
                        "exports": ["service_url"],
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
                                {"key": "VLLM_URL", "value": "${vllm.service_url}/v1"},
                                {"key": "CHROMADB_URL", "value": "http://${chroma.internal_dns_name}:8000"},
                                {"key": "POSTGRES_HOST", "value": "${postgres.internal_dns_name}"},
                            ],
                        },
                    },
                ],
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
        self.assertEqual(
            set(services["llamastack_app"].get_sub_deployment_dependencies()), {"postgres", "chroma", "vllm"}
        )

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "api-service",
            "recipe_image_uri": "api:latest",
            "recipe_container_port": "${database.recipe_container_port}",
            "recipe_container_env": [
                {"key": "DB_PORT", "value": "${database.recipe_container_port}"},
                {"key": "DB_IMAGE", "value": "${database.recipe_image_uri}"},
            ],
        }

        digest.set_recipe(recipe)

        # Mock resolved recipe fields (not exports)
        resolved_recipe_fields = {"database": {"recipe_container_port": "5432", "recipe_image_uri": "postgres:13"}}

        digest.resolve_recipe_placeholders(resolved_recipe_fields)

        updated_recipe = digest.get_recipe()

        self.assertEqual(updated_recipe["recipe_container_port"], "5432")
        self.assertEqual(
            updated_recipe["recipe_container_env"],
            [{"key": "DB_PORT", "value": "5432"}, {"key": "DB_IMAGE", "value": "postgres:13"}],
        )

    def test_recipe_field_placeholder_resolution_complex(self):
        """Test recipe field placeholders in various recipe properties."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"key": "NODE_SHAPE", "value": "${compute.recipe_node_shape}"},
            ],
            "recipe_ephemeral_storage_size": "${storage.recipe_ephemeral_storage_size}",
        }

        digest.set_recipe(recipe)

        resolved_recipe_fields = {
            "base": {"recipe_image_uri": "ubuntu:20.04"},
            "frontend": {"recipe_container_port": "3000"},
            "scaling": {"recipe_replica_count": "3"},
            "compute": {"recipe_node_shape": "VM.Standard2.4"},
            "config": {"recipe_container_command": "server"},
            "storage": {"recipe_ephemeral_storage_size": "100"},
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"key": "API_PORT", "value": "${api.recipe_container_port}"},  # Recipe field
            ],
        }

        digest.set_recipe(recipe)

        # Mixed resolved values: some exports, some recipe fields
        resolved_values = {
            "base": {"recipe_image_uri": "node:16"},
            "api": {"recipe_container_port": "8080", "service_url": "https://api.example.com"},
            "database": {"internal_dns_name": "db.cluster.local", "recipe_container_port": "5432"},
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"key": "VALID", "value": "${valid.recipe_field}"},  # Valid format
            ],
        }

        digest.set_recipe(recipe)

        resolved_values = {"valid": {"recipe_field": "resolved_value"}}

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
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
                            "recipe_node_pool_size": 1,
                        },
                        "exports": ["internal_dns_name"],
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
                                {"key": "CONFIG_URL", "value": "http://config:${config.recipe_container_port}"},
                                {
                                    "key": "DB_HOST",
                                    "value": "${database.internal_dns_name}",  # Export reference
                                },
                                {
                                    "key": "DB_PORT",
                                    "value": "${database.recipe_container_port}",  # Recipe field reference
                                },
                                {
                                    "key": "CACHE_HOST",
                                    "value": "${cache.internal_dns_name}",  # Export reference
                                },
                                {
                                    "key": "CACHE_PORT",
                                    "value": "${cache.recipe_container_port}",  # Recipe field reference
                                },
                            ],
                        },
                    },
                ],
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                    "volume_size_in_gbs": "${storage.recipe_ephemeral_storage_size}",
                }
            ],
            "output_object_storage": [
                {
                    "bucket_name": "output-bucket",
                    "mount_location": "/output",
                    "volume_size_in_gbs": "${storage.recipe_ephemeral_storage_size}",
                }
            ],
            "recipe_container_env": [
                {"key": "STORAGE_SIZE", "value": "${storage.recipe_ephemeral_storage_size}"},
                {"key": "STORAGE_SHAPE", "value": "${storage.recipe_node_shape}"},
            ],
        }

        digest.set_recipe(recipe)

        resolved_values = {"storage": {"recipe_ephemeral_storage_size": "500", "recipe_node_shape": "VM.Standard2.8"}}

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                {"key": "VALID", "value": "${valid.recipe_field}"},  # Valid format
            ],
        }

        digest.set_recipe(recipe)

        resolved_values = {"valid": {"recipe_field": "resolved_value"}}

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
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
                            "recipe_node_pool_size": 1,
                        },
                    },
                ],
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


@skip("skip / InvalidRecipeOutputObjectStorageTests")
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Import to trigger registration
        from api.control_plane.exporter import ExportCollector

        # Should have handlers registered
        self.assertIn("internal_dns_name", ExportCollector._handlers)
        self.assertIn("service_url", ExportCollector._handlers)

    def test_collect_deployment_exports_no_exports(self):
        """Test collecting exports when no exports are declared."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from api.control_plane.exporter import ExportCollector

        # Create a mock completed command with no exports
        mock_cmd = Digest()
        mock_cmd.add_data("sub_deployment_name", "test-service")
        mock_cmd.add_data("sub_deployment_exports", [])

        exports = ExportCollector.collect_deployment_exports(mock_cmd)

        # Should return empty dict
        self.assertEqual(exports, {})

    def test_collect_deployment_exports_unregistered_type(self):
        """Test collecting exports with unregistered export type."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from api.control_plane.exporter import ExportCollector

        # Create a mock completed command with unregistered export
        mock_cmd = Digest()
        mock_cmd.add_data("sub_deployment_name", "test-service")
        mock_cmd.add_data("sub_deployment_exports", ["unknown_export_type"])

        exports = ExportCollector.collect_deployment_exports(mock_cmd)

        # Should return empty dict and log warning
        self.assertEqual(exports, {})

    def test_get_deployed_resources_helper(self):
        """Test the get_deployed_resources helper method."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from api.control_plane.exporter import ExportCollector

        # Create a mock completed command with resources
        mock_cmd = Digest()
        mock_resources = [
            {"kind": "Service", "name": "test-svc", "namespace": "default"},
            {"kind": "Ingress", "name": "test-ing", "namespace": "default"},
            {"kind": "Service", "name": "other-svc", "namespace": "other"},
        ]
        mock_cmd.add_context_data("test_context", "resources", mock_resources)

        # Test getting all resources
        all_resources = ExportCollector.get_deployed_resources(mock_cmd, "test_context")
        self.assertEqual(len(all_resources), 3)

        # Test filtering by kind
        services = ExportCollector.get_deployed_resources(mock_cmd, "test_context", "Service")
        self.assertEqual(len(services), 2)
        self.assertTrue(all(r["kind"] == "Service" for r in services))

        # Test non-existent context
        empty_resources = ExportCollector.get_deployed_resources(mock_cmd, "nonexistent")
        self.assertEqual(len(empty_resources), 0)


class ExportCollectionErrorHandlingTests(TestCase):
    """
    Tests for export collection error handling in deployment groups.
    """

    def test_handle_deployment_group_activation_with_export_collection_failure(self):
        """Test that deployment group activation propagates ExportingVariableError when exports fail."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import ExportingVariableError

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to raise an ExportingVariableError
        # This simulates the case where deployment is ready but exports are empty/not found
        with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
            mock_collect.side_effect = ExportingVariableError(
                "Export internal_dns_name declared but could not extract value for test-service"
            )

            # Mock the _activate_dependent_deployments method to verify it's not called
            with patch.object(ControlPlaneManager, "_activate_dependent_deployments") as mock_activate:
                # The method should now raise ExportingVariableError instead of handling it gracefully
                with self.assertRaises(ExportingVariableError) as context:
                    ControlPlaneManager._handle_deployment_group_activation(mock_cmd)

                # Verify the error message
                self.assertIn(
                    "Export internal_dns_name declared but could not extract value for test-service",
                    str(context.exception),
                )

                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)

                # Verify that _activate_dependent_deployments was NOT called due to the error
                mock_activate.assert_not_called()

    def test_handle_deployment_group_activation_with_successful_export_collection(self):
        """Test that deployment group activation works normally when export collection succeeds."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to return successful exports
        mock_exports = {"internal_dns_name": "test-service.default.svc.cluster.local"}
        with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
            mock_collect.return_value = mock_exports

            # Mock the _activate_dependent_deployments method to verify it's called
            with patch.object(ControlPlaneManager, "_activate_dependent_deployments") as mock_activate:
                # Call the method under test
                ControlPlaneManager._handle_deployment_group_activation(mock_cmd)

                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)

                # Verify that _activate_dependent_deployments was called with correct parameters
                mock_activate.assert_called_once_with("test-group-id", "test-service", mock_exports)

    def test_handle_deployment_group_activation_with_no_exports_declared(self):
        """Test that deployment group activation works when no exports are declared."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager

        # Create a mock command that represents an activated deployment with no exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "test-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "test-service"
        mock_cmd.get_sub_deployment_exports.return_value = []  # No exports declared

        # Mock ExportCollector to return empty exports
        with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
            mock_collect.return_value = {}

            # Mock the _activate_dependent_deployments method to verify it's called
            with patch.object(ControlPlaneManager, "_activate_dependent_deployments") as mock_activate:
                # Call the method under test
                ControlPlaneManager._handle_deployment_group_activation(mock_cmd)

                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)

                # Verify that _activate_dependent_deployments was called even with no exports
                mock_activate.assert_called_once_with("test-group-id", "test-service", {})

    def test_deployment_ready_but_exports_empty_monitoring_state(self):
        """Test that ExportingVariableError is raised when deployment is MONITORING but exports are empty."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should raise ExportingVariableError when export is empty
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify error message mentions that export was declared but could not extract value
            self.assertIn("Export internal_dns_name declared but could not extract value", str(context.exception))
            self.assertIn("test-service", str(context.exception))

    def test_deployment_ready_but_exports_empty_completed_state(self):
        """Test that ExportingVariableError is raised when deployment is COMPLETED but exports are empty."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should raise ExportingVariableError when export is None
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify error message mentions that export was declared but could not extract value
            self.assertIn("Export service_url declared but could not extract value", str(context.exception))
            self.assertIn("completed-service", str(context.exception))

    def test_deployment_ready_but_export_handler_throws_exception(self):
        """Test that ExportingVariableError is raised when deployment is ready but export handler throws exception."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from kubernetes.client.rest import ApiException

        from api.control_plane.exporter import ExportCollector
        from api.exceptions import ExportingVariableError
        from api.models.deployment import Deployment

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

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should raise ExportingVariableError wrapping the original exception
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify error message mentions the extraction error
            self.assertIn("Error extracting internal_dns_name from error-service", str(context.exception))
            self.assertIn("Service not found", str(context.exception))

    def test_deployment_ready_but_multiple_exports_some_fail(self):
        """Test that ExportingVariableError is raised when some exports fail while others succeed."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

        ExportCollector._handlers = {"internal_dns_name": mock_handler_success, "service_url": mock_handler_fail}

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should raise ExportingVariableError when one export fails
            with self.assertRaises(ExportingVariableError) as context:
                ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify error message mentions the failed export
            self.assertIn("Export service_url declared but could not extract value", str(context.exception))
            self.assertIn("mixed-service", str(context.exception))

    def test_deployment_ready_but_export_handler_returns_whitespace(self):
        """Test that whitespace-only export values are considered valid (truthy)."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should NOT raise exception - whitespace is truthy
            result = ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify whitespace value is preserved
            self.assertEqual(result, {"internal_dns_name": "   \n\t  "})

    def test_deployment_ready_export_collection_integration_with_manager(self):
        """Test that manager properly propagates export collection failures during dependency resolution."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import ExportingVariableError

        # Create a mock deployment command
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "integration-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "integration-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock a deployment that is ready but has failed exports
        mock_deployment = Mock()
        mock_deployment.command = {"data": {"deployment_group_id": "integration-group-id"}}

        with patch("api.models.deployment.Deployment.get_all_current_entries") as mock_get_entries:
            mock_get_entries.return_value = [mock_deployment]

            # Mock Digest constructor
            with patch("api.control_plane.manager.Digest") as mock_digest_class:
                mock_digest_class.return_value = mock_cmd

                # Mock ExportCollector to raise error (deployment ready but exports empty)
                with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
                    mock_collect.side_effect = ExportingVariableError(
                        "Export internal_dns_name declared but could not extract value for integration-service"
                    )

                    # Mock recipe properties collection
                    with patch.object(ControlPlaneManager, "_collect_recipe_properties") as mock_recipe_props:
                        mock_recipe_props.return_value = {"recipe_container_port": "8080"}

                        # Call should raise ExportingVariableError instead of handling it gracefully
                        with self.assertRaises(ExportingVariableError) as context:
                            ControlPlaneManager._build_resolved_exports_for_deployment("integration-group-id", mock_cmd)

                        # Verify the error message
                        self.assertIn(
                            "Export internal_dns_name declared but could not extract value for integration-service",
                            str(context.exception),
                        )

    def test_deployment_not_ready_skips_export_collection(self):
        """Test that export collection is skipped when deployment is not ready for dependents."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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

        with patch("api.control_plane.exporter.export_collector.Deployment.objects.get") as mock_get:
            mock_get.return_value = mock_deployment

            # Should return empty dict without calling export handlers
            result = ExportCollector.collect_deployment_exports(mock_cmd)

            # Verify no exports collected
            self.assertEqual(result, {})

            # Verify export handler was not called
            mock_handler.extract.assert_not_called()

    def test_deployment_group_activation_raises_error_with_ready_but_empty_exports(self):
        """Test that deployment group activation raises ExportingVariableError when deployment is ready but exports are empty."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import ExportingVariableError

        # Create a mock command that represents an activated deployment with exports
        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "ready-but-empty-group-id"
        mock_cmd.get_sub_deployment_name.return_value = "ready-but-empty-service"
        mock_cmd.get_sub_deployment_exports.return_value = ["internal_dns_name"]

        # Mock ExportCollector to raise ExportingVariableError (deployment ready but exports empty)
        with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
            mock_collect.side_effect = ExportingVariableError(
                "Export internal_dns_name declared but could not extract value for ready-but-empty-service"
            )

            # Mock the _activate_dependent_deployments method to verify it's not called
            with patch.object(ControlPlaneManager, "_activate_dependent_deployments") as mock_activate:
                # This should raise ExportingVariableError instead of handling it gracefully
                with self.assertRaises(ExportingVariableError) as context:
                    ControlPlaneManager._handle_deployment_group_activation(mock_cmd)

                # Verify the error message
                self.assertIn(
                    "Export internal_dns_name declared but could not extract value for ready-but-empty-service",
                    str(context.exception),
                )

                # Verify that collect_deployment_exports was called
                mock_collect.assert_called_once_with(mock_cmd)

                # Verify that _activate_dependent_deployments was NOT called due to the export failure
                mock_activate.assert_not_called()

    def test_export_collection_error_propagation_in_deployment_group_context(self):
        """Test that ExportingVariableError propagates correctly in deployment group context when exports fail."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import ExportingVariableError

        # Create mock deployments representing a deployment group
        mock_ready_deployment = Mock()
        mock_ready_deployment.command = {"data": {"deployment_group_id": "error-test-group"}}

        mock_waiting_deployment = Mock()
        mock_waiting_deployment.command = {"data": {"deployment_group_id": "error-test-group"}}
        mock_waiting_deployment.get_cmd.return_value = Mock(spec=Digest)
        mock_waiting_deployment.get_cmd.return_value.get_sub_deployment_dependencies.return_value = ["ready-service"]
        mock_waiting_deployment.get_cmd.return_value.get_sub_deployment_name.return_value = "waiting-service"

        # Mock the database queries
        with patch("api.models.deployment.Deployment.get_all_current_entries") as mock_get_all:
            mock_get_all.return_value = [mock_ready_deployment]

            with patch("api.models.deployment.Deployment.objects.filter") as mock_filter:
                mock_filter.return_value = [mock_waiting_deployment]

                # Mock Digest constructor
                with patch("api.control_plane.manager.Digest") as mock_digest_class:
                    mock_ready_cmd = Mock(spec=Digest)
                    mock_ready_cmd.get_data.return_value = "error-test-group"
                    mock_ready_cmd.get_sub_deployment_name.return_value = "ready-service"
                    mock_digest_class.return_value = mock_ready_cmd

                    # Mock ExportCollector to raise error for ready deployment
                    with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
                        mock_collect.side_effect = ExportingVariableError(
                            "Export internal_dns_name declared but could not extract value for ready-service"
                        )

                        # Mock recipe properties collection
                        with patch.object(ControlPlaneManager, "_collect_recipe_properties") as mock_recipe_props:
                            mock_recipe_props.return_value = {"recipe_container_port": "8080"}

                            # Call should raise ExportingVariableError instead of handling it gracefully
                            with self.assertRaises(ExportingVariableError) as context:
                                ControlPlaneManager._build_resolved_exports_for_deployment(
                                    "error-test-group", mock_ready_cmd
                                )

                            # Verify the error message
                            self.assertIn(
                                "Export internal_dns_name declared but could not extract value for ready-service",
                                str(context.exception),
                            )

                            # Verify export collection was attempted
                            mock_collect.assert_called_once_with(mock_ready_cmd)

    def test_build_resolved_exports_for_deployment_with_export_collection_failure(self):
        """Test that _build_resolved_exports_for_deployment propagates ExportingVariableError when exports fail."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        from unittest.mock import Mock, patch

        from api.control_plane.digest import Digest
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import ExportingVariableError

        # Create a proper mock deployment with command data structure
        mock_deployment = Mock()
        mock_deployment.command = {"data": {"deployment_group_id": "test-group-id"}}

        # Mock the database query to return our mock deployment
        with patch("api.models.deployment.Deployment.get_all_current_entries") as mock_get_entries:
            mock_get_entries.return_value = [mock_deployment]

            # Mock Digest constructor and its methods
            with patch("api.control_plane.manager.Digest") as mock_digest_class:
                mock_cmd = Mock(spec=Digest)
                mock_cmd.get_data.return_value = "test-group-id"
                mock_cmd.get_sub_deployment_name.return_value = "test-service"
                mock_digest_class.return_value = mock_cmd

                # Mock ExportCollector to raise an ExportingVariableError
                with patch("api.control_plane.manager.ExportCollector.collect_deployment_exports") as mock_collect:
                    mock_collect.side_effect = ExportingVariableError(
                        "Export internal_dns_name declared but could not extract value for test-service"
                    )

                    # Mock _collect_recipe_properties to return some recipe properties
                    with patch.object(ControlPlaneManager, "_collect_recipe_properties") as mock_recipe_props:
                        mock_recipe_props.return_value = {"recipe_container_port": "8080"}

                        # The method should now raise ExportingVariableError instead of handling it gracefully
                        with self.assertRaises(ExportingVariableError) as context:
                            ControlPlaneManager._build_resolved_exports_for_deployment("test-group-id", mock_cmd)

                        # Verify the error message
                        self.assertIn(
                            "Export internal_dns_name declared but could not extract value for test-service",
                            str(context.exception),
                        )

                        # Verify that collect_deployment_exports was called and failed
                        mock_collect.assert_called_once_with(mock_cmd)


class DigestInferenceGatewayTests(TestCase):
    """Test cases for inference gateway related methods in Digest class"""

    def setUp(self):
        """Set up test fixtures"""
        self.digest = Digest()

    def test_is_inference_gateway_api_key_enabled_true(self):
        """Test is_inference_gateway_api_key_enabled returns True when enabled"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        recipe = {
            "deployment_name": "test-service",
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "recipe_inference_gateway": {
                "model_name": "llama",
                "api_key": "test-api-key",
            },
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertTrue(cmd.is_inference_gateway_api_key_enabled())

    def test_is_inference_gateway_api_key_enabled_not_present(self):
        """Test is_inference_gateway_api_key_enabled returns False when key not present"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        recipe = {
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "deployment_name": "test-service",
            "recipe_inference_gateway": {"model_name": "llama"},
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertFalse(cmd.is_inference_gateway_api_key_enabled())

    def test_is_using_inference_gateway_true(self):
        """Test is_using_inference_gateway returns True when enabled"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        digest = Digest()
        recipe = {
            "deployment_name": "test-service",
            "recipe_mode": "service",
            "recipe_image_uri": "test:latest",
            "recipe_inference_gateway": {"model_name": "llama"},
        }
        result = digest.accept_contract_recipe(recipe)
        cmd = result[0]
        self.assertTrue(cmd.is_using_inference_gateway())

    def test_is_using_inference_gateway_false(self):
        """Test is_using_inference_gateway returns False when disabled"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        internals = {}
        params = {
            self.digest.inference_gateway_api_key: "test-api-key",
            self.digest.inference_gateway_url_path: "/custom/models",
            self.digest.inference_gateway_model_name: "test-model",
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        internals = {}
        params = {
            self.digest.inference_gateway_url_path: "/models",
            self.digest.inference_gateway_model_name: "test-model",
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                "model_name": "my-test-model",
            },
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
            },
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {
            "recipe_mode": "service",
            "deployment_name": "invalid-inference",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {},  # Empty config - missing required model_name
        }

        # This should fail validation due to missing required model_name field
        from api.control_plane.validator.api_contract_validator import ApiContractValidator

        cmd = ApiContractValidator.validate_recipe(recipe)

        # Verify that validation errors were detected
        self.assertTrue(cmd.is_validation_errors_detected())

        # Check that the error message mentions the missing model_name
        validation_errors = cmd.get_validation_errors()
        self.assertTrue(
            any("model_name" in error for error in validation_errors),
            f"Expected model_name validation error, got: {validation_errors}",
        )

    def test_recipe_without_inference_gateway(self):
        """Test recipe processing without inference gateway configuration"""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        recipe = {
            "recipe_mode": "service",
            "deployment_name": "regular-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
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
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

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
                            "recipe_node_pool_size": 1,
                        },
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
                                "model_name": "llama-7b",
                            },
                        },
                    },
                ],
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
        cmd.add_data("canonical_name", canonical_name)
        cmd.add_data("deployment_group_id", group_id)
        cmd.add_data("deployment_group_name", group_name)
        Deployment.create_entry(cmd, uuid, state=state)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_deployment_groups_key_present(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        workspace = ClusterInterface.get_workspace()
        self.assertIn("deployment_groups", workspace)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_deployment_groups_empty_when_no_group_deployments(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        workspace = ClusterInterface.get_workspace()
        self.assertEqual(workspace["deployment_groups"], {})

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_single_group_with_one_deployment(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        self._make_group_deployment(
            canonical_name="my-service-abc12345",
            group_name="my-stack",
            group_id="abc12345abc12345abc12345abc12345",
            uuid="uuid-001",
        )

        workspace = ClusterInterface.get_workspace()
        groups = workspace["deployment_groups"]

        self.assertIn("my-stack", groups)
        self.assertEqual(groups["my-stack"]["deployment_group_id"], "abc12345abc12345abc12345abc12345")
        self.assertIn("my-service-abc12345", groups["my-stack"]["deployments"])
        self.assertEqual(groups["my-stack"]["deployments"]["my-service-abc12345"]["uuid"], "uuid-001")
        self.assertEqual(groups["my-stack"]["deployments"]["my-service-abc12345"]["state"], Deployment.States.ACTIVE)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_single_group_with_multiple_sub_deployments(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        group_id = "deadbeefdeadbeefdeadbeefdeadbeef"
        self._make_group_deployment(
            "embedding-deadbeef", "inference-stack", group_id, "uuid-embed", state=Deployment.States.MONITORING
        )
        self._make_group_deployment(
            "llm-server-deadbeef", "inference-stack", group_id, "uuid-llm", state=Deployment.States.DEPLOYING
        )

        workspace = ClusterInterface.get_workspace()
        groups = workspace["deployment_groups"]

        self.assertIn("inference-stack", groups)
        deps = groups["inference-stack"]["deployments"]
        self.assertEqual(len(deps), 2)
        self.assertEqual(deps["embedding-deadbeef"]["uuid"], "uuid-embed")
        self.assertEqual(deps["embedding-deadbeef"]["state"], Deployment.States.MONITORING)
        self.assertEqual(deps["llm-server-deadbeef"]["uuid"], "uuid-llm")
        self.assertEqual(deps["llm-server-deadbeef"]["state"], Deployment.States.DEPLOYING)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_multiple_groups_returned_separately(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        self._make_group_deployment("svc-a-aaaabbbb", "group-a", "aaaabbbbaaaabbbbaaaabbbbaaaabbbb", "uuid-a")
        self._make_group_deployment("svc-b-ccccdddd", "group-b", "ccccddddccccddddccccddddccccdddd", "uuid-b")

        workspace = ClusterInterface.get_workspace()
        groups = workspace["deployment_groups"]

        self.assertIn("group-a", groups)
        self.assertIn("group-b", groups)
        self.assertNotEqual(groups["group-a"]["deployment_group_id"], groups["group-b"]["deployment_group_id"])

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_archived_deployments_excluded(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        self._make_group_deployment(
            "active-svc-aabbccdd",
            "my-group",
            "aabbccddaabbccddaabbccddaabbccdd",
            "uuid-active",
            state=Deployment.States.ACTIVE,
        )
        self._make_group_deployment(
            "archived-svc-aabbccdd",
            "my-group",
            "aabbccddaabbccddaabbccddaabbccdd",
            "uuid-archived",
            state=Deployment.States.ARCHIVED,
        )

        workspace = ClusterInterface.get_workspace()
        deps = workspace["deployment_groups"]["my-group"]["deployments"]

        self.assertIn("active-svc-aabbccdd", deps)
        self.assertNotIn("archived-svc-aabbccdd", deps)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all", return_value=[])
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all", return_value=[])
    def test_standalone_deployments_not_in_groups(self, _ingress, _service, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # A deployment with no deployment_group_id should not appear in deployment_groups
        standalone = Digest()
        standalone.add_data("canonical_name", "standalone-recipe")
        Deployment.create_entry(standalone, "uuid-standalone")

        workspace = ClusterInterface.get_workspace()
        self.assertEqual(workspace["deployment_groups"], {})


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

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_ingress_and_service_list_both_called(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ingress.return_value = []
        mock_service_list.return_value = []

        ClusterInterface.get_workspace()

        mock_ingress.assert_called_once()
        mock_service_list.assert_called_once()

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_service_status_only_called_for_relevant_lb_services(
        self, mock_ingress, mock_service_list, mock_status, _version
    ):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service("ingress-nginx-controller", "cluster-tools", "LoadBalancer"),
            self._make_mock_service("recipe-my-model-abc123", "default", "LoadBalancer"),
            self._make_mock_service("some-other-lb", "default", "LoadBalancer"),  # irrelevant — should be skipped
            self._make_mock_service("a-cluster-ip-svc", "default", "ClusterIP"),  # not LB — should be skipped
        ]
        mock_status.return_value = self._make_mock_status("1.2.3.4")

        ClusterInterface.get_workspace()

        # Only the two relevant LB services should trigger a status fetch
        self.assertEqual(mock_status.call_count, 2)
        called_names = {c.args[0] for c in mock_status.call_args_list}
        self.assertIn("ingress-nginx-controller", called_names)
        self.assertIn("recipe-my-model-abc123", called_names)
        self.assertNotIn("some-other-lb", called_names)

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_service_status_not_called_when_no_relevant_lb_services(
        self, mock_ingress, mock_service_list, mock_status, _version
    ):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service("some-other-lb", "default", "LoadBalancer"),
        ]

        ClusterInterface.get_workspace()

        mock_status.assert_not_called()

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_lb_service_ip_appears_in_system(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service("ingress-nginx-controller", "cluster-tools", "LoadBalancer"),
        ]
        mock_status.return_value = self._make_mock_status("10.0.0.1")

        workspace = ClusterInterface.get_workspace()

        self.assertIn("ingress-nginx-controller", workspace["system"])
        self.assertEqual(workspace["system"]["ingress-nginx-controller"]["public_ip"], "10.0.0.1")

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_recipe_lb_service_ip_appears_in_recipes(self, mock_ingress, mock_service_list, mock_status, _version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ingress.return_value = []
        mock_service_list.return_value = [
            self._make_mock_service("recipe-my-model-abc123", "default", "LoadBalancer"),
        ]
        mock_status.return_value = self._make_mock_status("10.0.0.2")

        workspace = ClusterInterface.get_workspace()

        self.assertIn("my-model-abc123", workspace["recipes"])
        self.assertEqual(workspace["recipes"]["my-model-abc123"]["public_ip"], "10.0.0.2")

    @patch("api.control_plane.cluster.KubernetesDao.get_kubernetes_version", return_value="v1.31.1")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_status")
    @patch("api.control_plane.cluster.KubernetesDao.get_service_list_all")
    @patch("api.control_plane.cluster.KubernetesDao.get_ingress_list_all")
    def test_parallel_io_faster_than_sequential(self, mock_ingress, mock_service_list, mock_status, _version):
        """Ingress and service list calls overlap in time — wall time should be less than their sum."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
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
        "clusters": [
            {
                "cluster": {
                    "certificate-authority-data": None,  # set in setUp
                    "server": "https://10.0.0.1:6443",
                }
            }
        ]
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

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_two_digit_patch_version_not_truncated(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = "v1.32.10"

        userdata = self._decode_userdata(InstanceResources.build_userdata(self.cmd))
        self.assertIn("kubernetes_version=v1.32.10", userdata)
        self.assertNotIn("kubernetes_version=v1.32.1\n", userdata)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_single_digit_patch_version(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = "v1.31.1"

        userdata = self._decode_userdata(InstanceResources.build_userdata(self.cmd))
        self.assertIn("kubernetes_version=v1.31.1", userdata)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_none_version_raises(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = None

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_empty_version_raises(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = ""

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_malformed_version_raises(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = "1.31.1"  # missing v prefix

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.InstanceResources.fetch_kube_config_yaml")
    def test_version_with_suffix_raises(self, mock_cfg, mock_version):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cfg.return_value = self.MOCK_KUBECONFIG
        mock_version.return_value = "v1.31.1-custom"

        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(self.cmd)


# ---------------------------------------------------------------------------
# ControlPlaneManager tests
# ---------------------------------------------------------------------------


class ControlPlaneManagerStaticMethodTests(unittest.TestCase):
    """Cover pure / static utility methods on ControlPlaneManager (no DB)."""

    def test_get_recipe_md5_hash_is_stable_and_unique(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        a = ControlPlaneManager.get_recipe_md5_hash("hello")
        b = ControlPlaneManager.get_recipe_md5_hash("hello")
        c = ControlPlaneManager.get_recipe_md5_hash("world")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a), 32)  # md5 hex digest length

    def test_is_directive_commission(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        self.assertTrue(ControlPlaneManager.is_directive_commission("commission"))
        self.assertFalse(ControlPlaneManager.is_directive_commission("decommission"))
        self.assertFalse(ControlPlaneManager.is_directive_commission("anything-else"))

    def test_process_oci_client_timeout_restarts_clients(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        with (
            patch("api.control_plane.manager.restart_k8s_client") as mock_k8s,
            patch("api.control_plane.manager.restart_oci_client") as mock_oci,
        ):
            ControlPlaneManager.process_oci_client_timeout("synopsis-text")
            mock_k8s.assert_called_once()
            mock_oci.assert_called_once()

    def test_process_ephemeral_exception_logs_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        # Should not raise and shouldn't restart clients.
        with (
            patch("api.control_plane.manager.restart_k8s_client") as mock_k8s,
            patch("api.control_plane.manager.restart_oci_client") as mock_oci,
        ):
            ControlPlaneManager.process_ephemeral_exception("ephemeral synopsis")
            mock_k8s.assert_not_called()
            mock_oci.assert_not_called()


class ControlPlaneLeaseManagerTests(unittest.TestCase):
    """Cover lease acquire/discard branches in ControlPlaneLeaseManager."""

    def setUp(self):
        from api.control_plane.manager import ControlPlaneLeaseManager

        self.cls = ControlPlaneLeaseManager
        self.cls.local_leases.clear()

    def tearDown(self):
        self.cls.local_leases.clear()

    def _cmd_with_uuid(self, uuid):
        cmd = Mock(spec=Digest)
        cmd.get_data.side_effect = lambda key, required=False, default=None: (uuid if key == "uuid" else default)
        return cmd

    def test_acquire_lease_fresh(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._cmd_with_uuid("lease-uuid-1")
        self.cls.acquire_lease(cmd)
        self.assertIn("lease-uuid-1", self.cls.local_leases)

    def test_acquire_lease_same_thread_reentrant(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._cmd_with_uuid("lease-uuid-2")
        self.cls.acquire_lease(cmd)
        # second call from same thread is a no-op (does not raise)
        self.cls.acquire_lease(cmd)

    def test_acquire_lease_busy_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import LeaseBusyError

        cmd = self._cmd_with_uuid("lease-uuid-3")
        # Manually plant a foreign thread id so loop will exhaust retries.
        self.cls.local_leases["lease-uuid-3"] = 999999  # impossible ident
        with patch("api.control_plane.manager.time.sleep"), self.assertRaises(LeaseBusyError):
            self.cls.acquire_lease(cmd)

    def test_discard_lease_when_holder(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._cmd_with_uuid("lease-uuid-4")
        self.cls.acquire_lease(cmd)
        self.cls.discard_lease(cmd)
        self.assertNotIn("lease-uuid-4", self.cls.local_leases)

    def test_discard_lease_when_no_holder_is_noop(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._cmd_with_uuid("lease-uuid-5")
        # nothing in local_leases, should silently return
        self.cls.discard_lease(cmd)

    def test_discard_lease_other_thread_owner_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import LeaseCollisionError

        cmd = self._cmd_with_uuid("lease-uuid-6")
        # foreign thread id
        self.cls.local_leases["lease-uuid-6"] = 999999
        with self.assertRaises(LeaseCollisionError):
            self.cls.discard_lease(cmd)

    def test_reacquire_lease_delegates(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._cmd_with_uuid("lease-uuid-7")
        self.cls.acquire_lease(cmd)
        # reacquire is just acquire_lease again
        self.cls.reacquire_lease(cmd)
        self.assertIn("lease-uuid-7", self.cls.local_leases)

    def test_reclaim_lease_orphans_is_noop(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Currently a pass-through; just ensure it doesn't blow up.
        self.cls.reclaim_lease_orphans()


class ControlPlaneValidatorTests(unittest.TestCase):
    """Cover validation of the static steps lists against the handlers map."""

    def test_validate_steps_list_passes_for_real_lists(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import (
            ControlPlaneValidator,
            service_commission_steps,
            service_decommission_steps,
        )

        ControlPlaneValidator.validate_steps_list(service_commission_steps)
        ControlPlaneValidator.validate_steps_list(service_decommission_steps)

    def test_validate_steps_list_raises_on_unknown_handler(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneValidator

        with self.assertRaises(ControlPlaneError):
            ControlPlaneValidator.validate_steps_list([{"name": "deploy_does_not_exist", "state": "-"}])

    def test_validate_runs_all_lists_without_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneValidator

        ControlPlaneValidator.validate()


class ControlPlaneManagerDeploymentTests(TestCase):
    """Manager-level tests that hit the ORM."""

    def _service_recipe(self, deployment_name="my-dep"):
        return {
            "recipe_id": "r",
            "recipe_mode": "service",
            "deployment_name": deployment_name,
            "recipe_image_uri": "iad.ocir.io/foo/bar:tag",
            "recipe_compartment_ocid": "ocid1.compartment.oc1..test",
        }

    def test_create_deployment_single(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        recipe = self._service_recipe("create-single")
        cmd = ControlPlaneManager.create_deployment(recipe)
        self.assertIsInstance(cmd, Digest)
        self.assertEqual(cmd.get_directive(), "commission")
        # Deployment row was created
        self.assertIsNotNone(Deployment.get_entry_by_uuid(cmd.get_uuid()))

    def test_create_new_command_invalid_mode_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager
        from api.exceptions import RecipeError

        # First create a valid recipe then mutate it so mode_steps_map lookup fails.
        # We patch mode_steps_map to be empty so the lookup raises KeyError.
        recipe = self._service_recipe("bad-mode-recipe")
        with patch("api.control_plane.manager.mode_steps_map", {}), self.assertRaises(RecipeError):
            ControlPlaneManager.create_new_command("commission", recipe, "uuid-bad-mode")

    def test_archive_deployment_updates_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        recipe = self._service_recipe("archive-target")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneManager.archive_deployment(cmd.get_uuid())
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.ARCHIVED)

    def test_get_digest_returns_digest(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        recipe = self._service_recipe("get-digest")
        cmd = ControlPlaneManager.create_deployment(recipe)
        recovered = ControlPlaneManager.get_digest(cmd.get_uuid())
        self.assertIsInstance(recovered, Digest)
        self.assertEqual(recovered.get_uuid(), cmd.get_uuid())

    def test_commission_deployment_sets_directive_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager

        recipe = self._service_recipe("commission-flow")
        cmd = ControlPlaneManager.create_deployment(recipe)
        # Need to clear local_leases since they accumulate across tests
        ControlPlaneLeaseManager.local_leases.clear()
        result = ControlPlaneManager.commission_deployment(cmd.get_uuid())
        self.assertEqual(result.get_directive(), "commission")

    def test_decommission_deployment_sets_directive(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager

        recipe = self._service_recipe("decommission-flow")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()
        result = ControlPlaneManager.decommission_deployment(cmd.get_uuid())
        self.assertEqual(result.get_directive(), "decommission")

    def test_delete_deployment_removes_entry(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager

        recipe = self._service_recipe("delete-me")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()
        ControlPlaneManager.delete_deployment(cmd.get_uuid())
        self.assertIsNone(Deployment.get_entry_by_uuid(cmd.get_uuid()))

    def test_collect_recipe_properties_filters_strings_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        cmd = Digest()
        cmd.set_recipe(
            {
                "recipe_id": "r1",
                "recipe_mode": "service",
                "deployment_name": "x",
                "recipe_node_pool_size": 2,
            }
        )
        props = ControlPlaneManager._collect_recipe_properties(cmd)
        # Should contain string keys from the recipe
        self.assertIn("recipe_id", props)
        self.assertIn("recipe_mode", props)
        self.assertIn("deployment_name", props)
        self.assertIn("recipe_node_pool_size", props)

    def test_are_all_dependencies_satisfied_no_deps_returns_true(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        cmd = Mock(spec=Digest)
        cmd.get_sub_deployment_dependencies.return_value = []
        self.assertTrue(ControlPlaneManager._are_all_dependencies_satisfied(cmd, {}))

    def test_are_all_dependencies_satisfied_no_group_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        cmd = Mock(spec=Digest)
        cmd.get_sub_deployment_dependencies.return_value = ["other-sub"]
        cmd.get_data.return_value = None  # no deployment_group_id
        self.assertTrue(ControlPlaneManager._are_all_dependencies_satisfied(cmd, {}))

    def test_are_all_dependencies_satisfied_dep_missing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        cmd = Mock(spec=Digest)
        cmd.get_sub_deployment_dependencies.return_value = ["other-sub"]
        cmd.get_data.return_value = "group-id"
        cmd.get_sub_deployment_name.return_value = "this-sub"

        # No deployments at all in DB; dep cannot be found
        result = ControlPlaneManager._are_all_dependencies_satisfied(cmd, {})
        self.assertFalse(result)

    def test_are_all_dependencies_satisfied_dep_present_but_not_ready(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        # Create a sub deployment that is NOT ready (ACTIVE).
        dep_cmd = Digest()
        dep_cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "dn"})
        dep_cmd.add_data("deployment_group_id", "group-deps-1")
        dep_cmd.add_data("sub_deployment_name", "upstream")
        Deployment.create_entry(dep_cmd, "uuid-upstream", state=Deployment.States.ACTIVE)

        cmd = Mock(spec=Digest)
        cmd.get_sub_deployment_dependencies.return_value = ["upstream"]
        cmd.get_data.return_value = "group-deps-1"
        cmd.get_sub_deployment_name.return_value = "downstream"

        self.assertFalse(ControlPlaneManager._are_all_dependencies_satisfied(cmd, {}))

    def test_are_all_dependencies_satisfied_dep_ready(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        # Create a sub deployment that IS ready (MONITORING).
        dep_cmd = Digest()
        dep_cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "dn"})
        dep_cmd.add_data("deployment_group_id", "group-deps-ready")
        dep_cmd.add_data("sub_deployment_name", "upstream-r")
        Deployment.create_entry(dep_cmd, "uuid-upstream-r", state=Deployment.States.MONITORING)

        cmd = Mock(spec=Digest)
        cmd.get_sub_deployment_dependencies.return_value = ["upstream-r"]
        cmd.get_data.return_value = "group-deps-ready"
        cmd.get_sub_deployment_name.return_value = "downstream-r"

        self.assertTrue(ControlPlaneManager._are_all_dependencies_satisfied(cmd, {}))

    def test_process_eligible_deployment_handles_control_plane_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager

        recipe = self._service_recipe("err-recipe")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()

        with patch.object(ControlPlaneManager, "process_acquired_deployment", side_effect=ControlPlaneError("boom")):
            # process_eligible_deployments swallows ControlPlaneError, sets state FAILED.
            ControlPlaneManager.process_eligible_deployments()

        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.FAILED)

    def test_process_eligible_deployment_handles_generic_exception(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager

        recipe = self._service_recipe("generic-err-recipe")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()

        with patch.object(ControlPlaneManager, "process_acquired_deployment", side_effect=RuntimeError("boom")):
            ControlPlaneManager.process_eligible_deployments()

        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.FAILED)

    def test_process_eligible_deployment_handles_ephemeral_error(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager
        from api.exceptions import ControlPlaneEphemeralError

        recipe = self._service_recipe("ephemeral-recipe")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()

        with (
            patch.object(
                ControlPlaneManager, "process_acquired_deployment", side_effect=ControlPlaneEphemeralError("eph")
            ),
            patch.object(ControlPlaneManager, "process_ephemeral_exception") as mock_eph,
        ):
            ControlPlaneManager.process_eligible_deployments()
            mock_eph.assert_called()

        # State should remain ACTIVE (ephemeral does not fail the deployment)
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.ACTIVE)

    def test_process_eligible_deployment_handles_oci_timeout(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneLeaseManager, ControlPlaneManager
        from api.exceptions import OCIConnectionTimeoutEphemeralError

        recipe = self._service_recipe("oci-timeout-recipe")
        cmd = ControlPlaneManager.create_deployment(recipe)
        ControlPlaneLeaseManager.local_leases.clear()

        with (
            patch.object(
                ControlPlaneManager,
                "process_acquired_deployment",
                side_effect=OCIConnectionTimeoutEphemeralError("oci"),
            ),
            patch.object(ControlPlaneManager, "process_oci_client_timeout") as mock_oci,
        ):
            ControlPlaneManager.process_eligible_deployments()
            mock_oci.assert_called()

    def test_background_processor_terminate_process_logs_and_exits(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneBackgroundProcessor

        with patch("api.control_plane.manager.os.kill") as mock_kill:
            ControlPlaneBackgroundProcessor.terminate_process()
            mock_kill.assert_called_once()

    def test_background_health_check_stalled_triggers_terminate(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneBackgroundProcessor

        ControlPlaneBackgroundProcessor.passes = 5
        ControlPlaneBackgroundProcessor.passes_tracker = 5  # equal -> stalled
        with patch.object(ControlPlaneBackgroundProcessor, "terminate_process") as mock_term:
            ControlPlaneBackgroundProcessor.background_health_check()
            mock_term.assert_called_once()

    def test_background_health_check_progressing_updates_tracker(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneBackgroundProcessor

        ControlPlaneBackgroundProcessor.passes = 10
        ControlPlaneBackgroundProcessor.passes_tracker = 5
        with patch.object(ControlPlaneBackgroundProcessor, "terminate_process") as mock_term:
            ControlPlaneBackgroundProcessor.background_health_check()
            mock_term.assert_not_called()
        self.assertEqual(ControlPlaneBackgroundProcessor.passes_tracker, 10)

    def test_process_acquired_deployment_scheduled_without_group_id(self):
        """SCHEDULED state with no group id should warn and return early."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        recipe = self._service_recipe("scheduled-no-group")
        cmd = ControlPlaneManager.create_deployment(recipe)
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        entry.state = Deployment.States.SCHEDULED
        entry.save()

        # Should return without raising
        ControlPlaneManager.process_acquired_deployment(cmd)
        # State should still be SCHEDULED
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.SCHEDULED)

    def test_process_acquired_deployment_scheduled_deps_not_met(self):
        """SCHEDULED with group_id but deps unmet should stay SCHEDULED."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        recipe = self._service_recipe("scheduled-deps-wait")
        cmd = ControlPlaneManager.create_deployment(recipe)
        cmd.add_data("deployment_group_id", "group-wait")
        cmd.add_data("sub_deployment_name", "this-sub")
        cmd.add_data("sub_deployment_dependencies", ["nonexistent-dep"])
        Deployment.update_entry(cmd)
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        entry.state = Deployment.States.SCHEDULED
        entry.save()

        # Deps not satisfied → returns early without state change.
        ControlPlaneManager.process_acquired_deployment(cmd)
        entry = Deployment.get_entry_by_uuid(cmd.get_uuid())
        self.assertEqual(entry.state, Deployment.States.SCHEDULED)

    def test_handle_deployment_group_activation_with_collected_exports(self):
        """Trigger _handle_deployment_group_activation with successful exports."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane.manager import ControlPlaneManager

        mock_cmd = Mock(spec=Digest)
        mock_cmd.get_data.return_value = "act-group"
        mock_cmd.get_sub_deployment_name.return_value = "act-sub"
        mock_cmd.get_sub_deployment_exports.return_value = []  # No declared exports

        with (
            patch("api.control_plane.manager.ExportCollector.collect_deployment_exports", return_value={}),
            patch.object(ControlPlaneManager, "_activate_dependent_deployments") as mock_activate,
        ):
            ControlPlaneManager._handle_deployment_group_activation(mock_cmd)
            mock_activate.assert_called_once_with("act-group", "act-sub", {})


# ---------------------------------------------------------------------------
# Digest extra tests (build_*, helpers, recipe getters)
# ---------------------------------------------------------------------------


class DigestRecipeGettersTests(unittest.TestCase):
    """Cover the simple getter methods that just read recipe fields."""

    def _digest_with(self, recipe_overrides=None):
        recipe = {
            "recipe_id": "r",
            "recipe_mode": "service",
            "deployment_name": "n",
        }
        if recipe_overrides:
            recipe.update(recipe_overrides)
        d = Digest()
        d.set_recipe(recipe)
        return d

    def test_get_recipe_ephemeral_storage(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_ephemeral_storage_size": 80})
        self.assertEqual(d.get_recipe_ephemeral_storage(), 80)

    def test_get_recipe_nvidia_gpu_count(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_nvidia_gpu_count": 4})
        self.assertEqual(d.get_recipe_nvidia_gpu_count(), 4)

    def test_get_recipe_boot_volume_size_in_gbs(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_boot_volume_size_in_gbs": 200})
        self.assertEqual(d.get_recipe_boot_volume_size_in_gbs(), 200)

    def test_get_recipe_node_pool_size(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_pool_size": 3})
        self.assertEqual(d.get_recipe_node_pool_size(), 3)

    def test_get_recipe_shared_memory_volume_size(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_shared_memory_volume_size_limit_in_mb": 512})
        self.assertEqual(d.get_recipe_shared_memory_volume_size(), 512)

    def test_get_recipe_storage_group_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_storage_group_id": 2000})
        self.assertEqual(d.get_recipe_storage_group_id(), 2000)

    def test_get_recipe_node_architecture(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_selector_arch": "amd64"})
        self.assertEqual(d.get_recipe_node_architecture(), "amd64")

    def test_set_internals_architecture_to_arm64(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.add_data("internals", {})
        # Hmm internals is via get_internals
        d.set_internals({})
        d.set_internals_architecture_to_arm64()
        self.assertEqual(d.get_internals().get("recipe_node_selector_arch"), "arm64")

    def test_get_recipe_flex_shape_ocpu_count(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_flex_shape_ocpu_count": 4})
        self.assertEqual(d.get_recipe_flex_shape_ocpu_count(), 4)

    def test_get_recipe_flex_shape_memory_size_in_gbs(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_flex_shape_memory_size_in_gbs": 32})
        self.assertEqual(d.get_recipe_flex_shape_memory_size_in_gbs(), 32)

    def test_get_recipe_container_env_args(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_container_env": [{"key": "K", "value": "V"}]})
        self.assertEqual(d.get_recipe_container_env(), [{"key": "K", "value": "V"}])
        d2 = self._digest_with({"recipe_container_command_args": ["a", "b"]})
        self.assertEqual(d2.get_recipe_container_args(), ["a", "b"])

    def test_get_recipe_subnet_ocids(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with(
            {
                "recipe_worker_subnet_nsg_ocid": "ws-nsg",
                "recipe_pod_subnet_ocid": "ps",
                "recipe_pod_subnet_nsg_ocid": "ps-nsg",
                "recipe_availability_domain": "AD-1",
            }
        )
        self.assertEqual(d.get_recipe_worker_subnet_nsg_ocid(), "ws-nsg")
        self.assertEqual(d.get_recipe_pod_subnet_ocid(), "ps")
        self.assertEqual(d.get_recipe_pod_subnet_nsg_ocid(), "ps-nsg")
        self.assertEqual(d.get_recipe_availability_domain(), "AD-1")

    def test_get_clean_recipe_ssh_key(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_public_ssh_key": "ssh-rsa AAA\nBBB"})
        self.assertEqual(d.get_clean_recipe_ssh_key(), "ssh-rsa AAABBB")
        d2 = self._digest_with({"recipe_public_ssh_key": ""})
        self.assertIsNone(d2.get_clean_recipe_ssh_key())
        d3 = self._digest_with()
        self.assertIsNone(d3.get_clean_recipe_ssh_key())

    def test_is_arm64_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_shape": "VM.Standard.A1.Flex"})
        self.assertTrue(d.is_arm64_shape())
        d2 = self._digest_with({"recipe_node_shape": "VM.GPU.A10.1"})
        self.assertFalse(d2.is_arm64_shape())

    def test_step_state_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        step = {"name": "deploy_x", "state": "-"}
        self.assertTrue(Digest.is_step_pending(step))
        Digest.set_step_active(step)
        self.assertTrue(Digest.is_step_active(step))
        Digest.set_step_done(step)
        self.assertTrue(Digest.is_step_done(step))
        Digest.set_step_canceled(step)
        self.assertTrue(Digest.is_step_canceled(step))
        Digest.set_step_deployment_state_change(step, "active")
        self.assertEqual(step["deployment_state"], "active")
        self.assertEqual(Digest.get_step_name(step), "deploy_x")

    def test_cancel_active_or_pending_steps(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_steps(
            [
                {"name": "a", "state": "-"},
                {"name": "b", "state": "active"},
                {"name": "c", "state": "done"},
            ]
        )
        d.cancel_active_or_pending_steps()
        steps = d.get_steps()
        self.assertEqual(steps[0]["state"], "canceled")  # pending → canceled
        self.assertEqual(steps[1]["state"], "canceled")  # active → canceled
        self.assertEqual(steps[2]["state"], "done")  # done stays done

    def test_add_steps_extends_existing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_steps([{"name": "a", "state": "-"}])
        d.add_steps([{"name": "b", "state": "-"}])
        self.assertEqual(len(d.get_steps()), 2)

    def test_assert_version_support_mismatch_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import CommandVersionNotSupportedError

        d = Digest(kind="corrino-9.9.9")
        with self.assertRaises(CommandVersionNotSupportedError):
            d.assert_version_support("corrino-1.0.0")

    def test_assert_version_support_matches(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest(kind="corrino-1.0.0")
        # Does not raise
        d.assert_version_support("corrino-1.0.0")

    def test_get_recipe_mode_invalid_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import RecipeError

        d = Digest()
        d.set_recipe({"recipe_mode": "nonexistent", "recipe_id": "r", "deployment_name": "n"})
        with self.assertRaises(RecipeError):
            d.get_recipe_mode()

    def test_directive_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_directive("commission")
        self.assertTrue(d.is_directive_commission())
        self.assertFalse(d.is_directive_decommission())
        d.set_directive("decommission")
        self.assertFalse(d.is_directive_commission())
        self.assertTrue(d.is_directive_decommission())

    def test_mode_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertTrue(self._digest_with({"recipe_mode": "service"}).is_service_mode())
        self.assertTrue(self._digest_with({"recipe_mode": "job"}).is_job_mode())
        self.assertTrue(self._digest_with({"recipe_mode": "update"}).is_update_mode())
        self.assertTrue(self._digest_with({"recipe_mode": "shared_node_pool"}).is_shared_pool_mode())
        self.assertTrue(self._digest_with({"recipe_mode": "team"}).is_team_mode())

    def test_is_team_mode_missing_returns_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.set_recipe({"recipe_id": "r", "deployment_name": "n"})  # no recipe_mode
        self.assertFalse(d.is_team_mode())

    def test_is_deployment_group(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"deployment_group": {"name": "g"}})
        self.assertTrue(d.is_deployment_group())
        self.assertFalse(self._digest_with().is_deployment_group())

    def test_recipe_disable_ingress(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_disable_ingress": True})
        self.assertTrue(d.is_recipe_ingress_disabled())
        self.assertFalse(self._digest_with().is_recipe_ingress_disabled())

    def test_is_recipe_nvaie_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"shared_pool_enable_nvaie": True})
        self.assertTrue(d.is_recipe_nvaie_enabled())
        self.assertFalse(self._digest_with().is_recipe_nvaie_enabled())

    def test_is_using_instance_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"shared_pool_use_instance_pool": True})
        self.assertTrue(d.is_using_instance_pool())
        self.assertFalse(self._digest_with().is_using_instance_pool())

    def test_get_max_pods_per_node(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_max_pods_per_node": 32})
        self.assertEqual(d.get_max_pods_per_node(), 32)

    def test_set_max_pods_per_node_default_noop_when_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_mode": "service"})
        d.set_max_pods_per_node_default()
        self.assertIsNone(d.get_max_pods_per_node())

    def test_set_max_pods_per_node_default_noop_no_mig(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_mode": "shared_node_pool"})
        d.set_max_pods_per_node_default()
        self.assertIsNone(d.get_max_pods_per_node())

    def test_set_max_pods_per_node_default_sets_when_mig_and_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane import MIG_MAX_PODS_PER_NODE

        d = self._digest_with(
            {
                "recipe_mode": "shared_node_pool",
                "shared_node_pool_mig_config": "all-1g.10gb",
            }
        )
        d.set_max_pods_per_node_default()
        self.assertEqual(d.get_max_pods_per_node(), MIG_MAX_PODS_PER_NODE)

    def test_set_max_pods_per_node_default_keeps_user_value(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with(
            {
                "recipe_mode": "shared_node_pool",
                "shared_node_pool_mig_config": "all-1g.10gb",
                "recipe_max_pods_per_node": 64,
            }
        )
        d.set_max_pods_per_node_default()
        # Existing value is preserved
        self.assertEqual(d.get_max_pods_per_node(), 64)

    def test_mig_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_with = self._digest_with(
            {
                "shared_node_pool_mig_config": "all-1g.10gb",
                "mig_resource_request": "1g.10gb",
            }
        )
        self.assertTrue(d_with.is_mig_config_enabled())
        self.assertTrue(d_with.is_mig_enabled_using_shared_pool())
        self.assertEqual(d_with.get_mig_config(), "all-1g.10gb")
        self.assertEqual(d_with.get_mig_resource_request(), "1g.10gb")
        # Negative side
        d_empty = self._digest_with()
        self.assertFalse(d_empty.is_mig_config_enabled())
        self.assertFalse(d_empty.is_mig_enabled_using_shared_pool())

    def test_node_name_and_labels(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with(
            {
                "recipe_node_name": "node-1",
                "recipe_node_labels": {"a": "b"},
            }
        )
        self.assertEqual(d.get_recipe_node_name(), "node-1")
        self.assertEqual(d.get_recipe_node_labels(), {"a": "b"})

    def test_internal_node_labels(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_internals({"recipe_node_labels": {"k": "v"}})
        self.assertEqual(d.get_internal_node_labels(), {"k": "v"})

    def test_is_node_autoscaling_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_internals({"recipe_node_autoscaling_enabled": True})
        self.assertTrue(d.is_node_autoscaling_enabled())
        d.set_internals({})
        self.assertFalse(d.is_node_autoscaling_enabled())

    def test_is_pod_autoscaling_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_internals({"recipe_pod_autoscaling_enabled": True})
        self.assertTrue(d.is_pod_autoscaling_enabled())
        d.set_internals({})
        self.assertFalse(d.is_pod_autoscaling_enabled())

    def test_get_min_max_nodes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_internals({"min_nodes": 1, "max_nodes": 5})
        self.assertEqual(d.get_min_nodes(), 1)
        self.assertEqual(d.get_max_nodes(), 5)

    def test_team_object_and_info_present(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_obj = self._digest_with({"team": {"team_name": "foo"}})
        self.assertTrue(d_obj.is_team_object_present())
        self.assertFalse(d_obj.is_team_info_present())
        d_info = self._digest_with({"recipe_team_info": {"team_name": "foo"}})
        self.assertTrue(d_info.is_team_info_present())
        self.assertFalse(d_info.is_team_object_present())

    def test_get_team_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_team = self._digest_with({"team": {"team_name": "TEAMUP"}})
        self.assertEqual(d_team.get_team_name(), "teamup")
        d_info = self._digest_with({"recipe_team_info": {"team_name": "INFO-TEAM"}})
        self.assertEqual(d_info.get_team_name(), "info-team")
        # Neither present
        d_none = self._digest_with()
        self.assertEqual(d_none.get_team_name(), "undefined-team-name")

    def test_is_recipe_using_dedicated_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_use_shared_node_pool": True})
        self.assertTrue(d.is_recipe_using_shared_node_pool())
        self.assertFalse(d.is_recipe_using_dedicated_node_pool())

    def test_get_shared_node_pool_props(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with(
            {
                "shared_node_pool_size": 2,
                "shared_node_pool_shape": "VM.GPU.A10.1",
                "shared_node_pool_selector": "Pool-Selector",
                "shared_node_pool_boot_volume_size_in_gbs": 500,
                "shared_node_pool_flex_shape_memory_size_in_gbs": 64,
                "shared_node_pool_flex_shape_ocpu_count": 8,
            }
        )
        self.assertEqual(d.get_shared_node_pool_size(), 2)
        # canonical-form applies to the selector string
        self.assertEqual(d.get_shared_node_pool_selector(), "pool-selector")
        self.assertEqual(d.get_shared_node_pool_boot_volume_size_in_gbs(), 500)
        self.assertEqual(d.get_shared_node_flex_shape_memory(), 64)
        self.assertEqual(d.get_shared_node_flex_shape_ocpu_count(), 8)
        self.assertTrue(d.is_shared_node_pool_boot_volume_expansion_requested())

    def test_get_recipe_using_shared_node_pool_selector(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # recipe_shared_node_pool_selector value is a string; canonical form is applied.
        d = self._digest_with({"recipe_shared_node_pool_selector": "MY-Selector"})
        self.assertEqual(d.get_recipe_using_shared_node_pool_selector(), "my-selector")

    def test_is_recipe_multinode_and_num_nodes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_multi = self._digest_with({"multinode_num_nodes_to_use_from_shared_pool": 3})
        self.assertTrue(d_multi.is_recipe_multinode())
        self.assertEqual(d_multi.get_recipe_multinode_num_nodes_requested_from_pool(), 3)
        self.assertFalse(self._digest_with().is_recipe_multinode())

    def test_is_rdma_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_rdma = self._digest_with({"multinode_rdma_enabled_in_shared_pool": True})
        self.assertTrue(d_rdma.is_rdma_enabled())
        self.assertFalse(self._digest_with().is_rdma_enabled())

    def test_skipping_capacity_and_quota_validation(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d_skip = self._digest_with({"skip_capacity_validation": True, "skip_quota_validation": True})
        self.assertTrue(d_skip.is_recipe_skipping_capacity_validation())
        self.assertTrue(d_skip.is_recipe_skipping_quota_validation())
        d_no = self._digest_with()
        self.assertFalse(d_no.is_recipe_skipping_capacity_validation())
        self.assertFalse(d_no.is_recipe_skipping_quota_validation())

    def test_validation_error_warning_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        # Initially empty
        self.assertFalse(d.is_validation_errors_detected())
        self.assertFalse(d.is_validation_warnings_detected())
        # Add an error
        d.log_validation_error("oops")
        self.assertTrue(d.is_validation_errors_detected())
        self.assertIn("oops", d.get_validation_errors())
        # Add a warning
        d.log_validation_warning("hmm")
        self.assertTrue(d.is_validation_warnings_detected())
        self.assertIn("hmm", d.get_validation_warnings())
        # Validation data structure is created
        self.assertIsNotNone(d.get_validation_data())

    def test_get_inference_gateway_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_inference_gateway": {"api_key": "k", "model_name": "m"}})
        self.assertEqual(d.get_inference_gateway().get("api_key"), "k")
        self.assertTrue(d.is_using_inference_gateway())
        self.assertTrue(d.is_inference_gateway_api_key_enabled())
        d2 = self._digest_with()
        self.assertFalse(d2.is_using_inference_gateway())

    def test_manifest_reference_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_manifest_reference("ctx", "name-1")
        self.assertEqual(d.get_manifest_reference("ctx"), "name-1")
        d.set_manifest_deployed("ctx", True)
        self.assertTrue(d.is_manifest_deployed("ctx"))
        d.set_manifest_type("ctx", "Deployment")
        self.assertEqual(d.get_manifest_type("ctx"), "Deployment")
        d.set_template_name("ctx", "tmpl.yaml")
        self.assertEqual(d.get_template_name("ctx"), "tmpl.yaml")

    def test_get_manifest_audit_filename(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_canonical_name("my-can")
        # filename embeds canonical name and context_key
        filename = d.get_manifest_audit_filename("recipe_deployment")
        self.assertIn("my-can", filename)
        self.assertIn("recipe_deployment", filename)
        self.assertTrue(filename.endswith(".yaml"))

    def test_get_node_pool_name_uses_canonical(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.set_canonical_name("my-deploy")
        # Includes canonical name (and possibly suffix)
        name = d.get_node_pool_name()
        self.assertIn("my-deploy", name)

    def test_get_recipe_node_pool_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_pool_name": "explicit-pool"})
        self.assertEqual(d.get_recipe_node_pool_name(), "explicit-pool")

    def test_get_recipe_pvcs_object_and_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"pvcs": {"volumes": [{"name": "p1"}, {"name": "p2"}]}})
        self.assertEqual(len(d.get_recipe_pvcs_list()), 2)
        self.assertIn("volumes", d.get_recipe_pvcs_object())

    def test_get_recipe_pvcs_list_empty(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        self.assertEqual(d.get_recipe_pvcs_list(), [])

    def test_should_retain_pvcs_after_undeploy(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"pvcs": {"retain_after_undeploy": True, "volumes": []}})
        self.assertTrue(d.should_retain_pvcs_after_undeploy())
        d_no = self._digest_with()
        self.assertFalse(d_no.should_retain_pvcs_after_undeploy())

    def test_should_use_existing_pvcs(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"pvcs": {"use_existing_pvc": True, "volumes": []}})
        self.assertTrue(d.should_use_existing_pvcs())
        d_off = self._digest_with({"pvcs": {"use_existing_pvc": False, "volumes": []}})
        self.assertFalse(d_off.should_use_existing_pvcs())
        d_missing = self._digest_with({"pvcs": {"volumes": []}})
        self.assertFalse(d_missing.should_use_existing_pvcs())
        d_none = self._digest_with()
        self.assertFalse(d_none.should_use_existing_pvcs())

    def test_get_recipe_configmaps_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_configmaps": [{"name": "cm1"}]})
        self.assertEqual(len(d.get_recipe_configmaps_list()), 1)
        self.assertEqual(self._digest_with().get_recipe_configmaps_list(), [])

    def test_get_recipe_input_output_object_storage_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with(
            {
                "input_object_storage": [{"bucket_name": "in1"}],
                "output_object_storage": [{"bucket_name": "out1"}],
                "input_file_system": [{"fs": "x"}],
            }
        )
        self.assertEqual(len(d.get_recipe_input_object_storage_list()), 1)
        self.assertEqual(len(d.get_recipe_output_object_storage_list()), 1)
        self.assertEqual(len(d.get_recipe_file_system_list()), 1)

    def test_object_storage_accessor_methods(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        decl = {
            "par": "https://par",
            "bucket_name": "b",
            "mount_location": "/x",
            "volume_size_in_gbs": 50,
            "file_system_ocid": "ocid.fs",
            "mount_target_ocid": "ocid.mt",
            "volume_handle": "h",
            "volume_name": "vname",
        }
        self.assertEqual(d.get_recipe_object_storage_par(decl), "https://par")
        self.assertEqual(d.get_recipe_object_storage_bucket_name(decl), "b")
        self.assertEqual(d.get_recipe_object_storage_mount_location(decl), "/x")
        self.assertEqual(d.get_recipe_object_storage_volume_size(decl), 50)
        self.assertEqual(d.get_recipe_file_system_ocid(decl), "ocid.fs")
        self.assertEqual(d.get_recipe_mount_target_ocid(decl), "ocid.mt")
        self.assertEqual(d.get_recipe_volume_handle(decl), "h")
        self.assertEqual(d.get_recipe_object_storage_internal_volume_name(decl), "vname")

    def test_sub_deployment_helpers(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.add_data("sub_deployment_name", "sub-1")
        d.add_data("sub_deployment_exports", ["service_url"])
        d.add_data("sub_deployment_dependencies", ["other"])
        d.add_data("deployment_group_id", "group-x")
        self.assertEqual(d.get_sub_deployment_name(), "sub-1")
        self.assertEqual(d.get_sub_deployment_exports(), ["service_url"])
        self.assertEqual(d.get_sub_deployment_dependencies(), ["other"])
        self.assertTrue(d.is_deployment_group_sub_deployment())

    def test_get_deployment_group_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.add_data("deployment_group_name", "my-group")
        self.assertEqual(d.get_deployment_group_name(), "my-group")

    def test_copy_creates_independent_digest(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with()
        d.add_data("k", "v")
        c = d.copy()
        self.assertIsInstance(c, Digest)
        # Mutating c.data shouldn't affect d.data
        c.add_data("k", "other")
        self.assertEqual(d.get_data("k"), "v")
        self.assertEqual(c.get_data("k"), "other")

    def test_is_recipe_boot_volume_expansion_requested(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_boot_volume_size_in_gbs": 200})
        self.assertTrue(d.is_recipe_boot_volume_expansion_requested())
        self.assertFalse(self._digest_with().is_recipe_boot_volume_expansion_requested())

    def test_get_node_image_ocid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_node_image_ocid": "ocid.img.1"})
        self.assertEqual(d.get_node_image_ocid(), "ocid.img.1")

    def test_is_recipe_bypassing_node_pool_provisioning(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"bypass_node_pool_provisioning": True})
        self.assertTrue(d.is_recipe_bypassing_node_pool_provisioning())

    def test_get_pod_utility_mount_location_classmethod(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # is_for_cli=True path
        self.assertEqual(Digest.get_pod_utility_mount_location("/foo", is_for_cli=True), "/oracle/foo")
        # default branch
        self.assertEqual(Digest.get_pod_utility_mount_location("/foo"), "/foo")
        # no leading slash
        self.assertEqual(Digest.get_pod_utility_mount_location("foo"), "/foo")

    def test_get_tensor_parallel_size_from_args(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_container_command_args": ["--tensor-parallel-size", "4"]})
        self.assertEqual(d.get_tensor_parallel_size_from_args(), 4)
        # short form
        d_short = self._digest_with({"recipe_container_command_args": ["-tp", "2"]})
        self.assertEqual(d_short.get_tensor_parallel_size_from_args(), 2)
        # missing → None
        self.assertIsNone(self._digest_with().get_tensor_parallel_size_from_args())
        # non-integer → None
        d_bad = self._digest_with({"recipe_container_command_args": ["--tensor-parallel-size", "$VAR"]})
        self.assertIsNone(d_bad.get_tensor_parallel_size_from_args())

    def test_get_tensor_parallel_size_from_env(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = self._digest_with({"recipe_container_env": [{"key": "tensor_parallel_size", "value": "8"}]})
        self.assertEqual(d.get_tensor_parallel_size_from_env(), 8)
        # Uppercase key (vLLM and most inference servers use uppercase env vars at
        # runtime) — should also match now that the lookup is case-insensitive.
        d_upper = self._digest_with({"recipe_container_env": [{"key": "TENSOR_PARALLEL_SIZE", "value": "4"}]})
        self.assertEqual(d_upper.get_tensor_parallel_size_from_env(), 4)
        # missing → None
        self.assertIsNone(
            self._digest_with(
                {"recipe_container_env": [{"key": "X", "value": "y"}]}
            ).get_tensor_parallel_size_from_env()
        )
        # non-integer → None
        d_bad = self._digest_with({"recipe_container_env": [{"key": "tensor_parallel_size", "value": "$VAR"}]})
        self.assertIsNone(d_bad.get_tensor_parallel_size_from_env())


class DigestBuildHelperTests(unittest.TestCase):
    """Tests for the build_* helpers on Digest (the missed-line region in coverage)."""

    def setUp(self):
        self.digest = Digest()
        self.digest.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        self.digest.set_canonical_name("n")

    def test_build_pvc_desc(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pvc = {"name": "pvc1", "mount_location": "/mnt", "volume_size_in_gbs": 100}
        desc = self.digest.build_pvc_desc(pvc)
        self.assertEqual(desc["name"], "pvc1")
        self.assertEqual(desc["volume_size_in_gbs_with_units"], "100Gi")

    def test_build_node_path_volume_desc(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"node_directory_path": "/mnt/host", "mount_location": "/mnt/in-pod"}
        desc = self.digest.build_node_path_volume_desc(vol, 1)
        self.assertEqual(desc["mount_location"], "/mnt/in-pod")
        self.assertEqual(desc["node_directory_path"], "/mnt/host")
        self.assertIn("n", desc["volume_name"])

    def test_build_file_system_desc(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {
            "file_system_ocid": "fs",
            "mount_target_ocid": "mt",
            "mount_location": "/data",
            "volume_size_in_gbs": 200,
        }
        desc = self.digest.build_file_system_desc(vol, 2)
        self.assertEqual(desc["volume_size_in_gbs"], 200)
        self.assertEqual(desc["volume_size_in_gbs_with_units"], "200Gi")
        self.assertIsNone(desc["volume_handle"])

    def test_build_output_volume_desc_basic(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b1", "mount_location": "/out", "volume_size_in_gbs": 50}
        desc = self.digest.build_output_volume_desc(vol, 3)
        self.assertIn("bulk-upload", desc["container_args"][0])
        self.assertEqual(desc["bucket_name"], "b1")

    def test_build_output_volume_desc_include_exclude_both_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import RecipeError

        vol = {
            "bucket_name": "b1",
            "mount_location": "/out",
            "volume_size_in_gbs": 50,
            "include": ["env"],
            "exclude": ["foo"],
        }
        with self.assertRaises(RecipeError):
            self.digest.build_output_volume_desc(vol, 4)

    def test_build_output_volume_desc_with_include_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b1", "mount_location": "/out", "volume_size_in_gbs": 50, "include": ["env"]}
        desc = self.digest.build_output_volume_desc(vol, 5)
        self.assertIn("--include env", desc["container_args"][0])

    def test_build_output_volume_desc_with_exclude_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b1", "mount_location": "/out", "volume_size_in_gbs": 50, "exclude": ["junk"]}
        desc = self.digest.build_output_volume_desc(vol, 6)
        self.assertIn("--exclude junk", desc["container_args"][0])

    def test_build_input_volume_desc_par_path(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"par": "https://par", "mount_location": "/in", "volume_size_in_gbs": 20, "include": ["a"]}
        desc = self.digest.build_input_volume_desc(vol, 7)
        self.assertIn("--pre-authenticated-request https://par", desc["container_args"][0])
        self.assertIn("--include a", desc["container_args"][0])

    def test_build_input_volume_desc_bucket_path(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b2", "mount_location": "/in", "volume_size_in_gbs": 20}
        desc = self.digest.build_input_volume_desc(vol, 8)
        self.assertIn("bulk-download", desc["container_args"][0])

    def test_build_input_volume_desc_bucket_include_exclude_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import RecipeError

        vol = {
            "bucket_name": "b2",
            "mount_location": "/in",
            "volume_size_in_gbs": 20,
            "include": ["a"],
            "exclude": ["b"],
        }
        with self.assertRaises(RecipeError):
            self.digest.build_input_volume_desc(vol, 9)

    def test_build_input_volume_desc_bucket_include_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b2", "mount_location": "/in", "volume_size_in_gbs": 20, "include": ["only-me"]}
        desc = self.digest.build_input_volume_desc(vol, 10)
        self.assertIn("--include only-me", desc["container_args"][0])

    def test_build_input_volume_desc_bucket_exclude_only(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vol = {"bucket_name": "b2", "mount_location": "/in", "volume_size_in_gbs": 20, "exclude": ["junk"]}
        desc = self.digest.build_input_volume_desc(vol, 11)
        self.assertIn("--exclude junk", desc["container_args"][0])

    def test_build_team_quota_desc_known_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.control_plane import SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING

        if not SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING:
            self.skipTest("No shapes mapped")
        shape = next(iter(SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING.keys()))
        quota = {"shape_name": shape, "cpu_nominal_quota": 8, "mem_nominal_quota": 16}
        result = self.digest.build_team_quota_desc(quota)
        self.assertEqual(result["shape_name"], shape)
        self.assertIn("resource_flavor", result)

    def test_build_team_quota_desc_unknown_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        quota = {"shape_name": "BOGUS.SHAPE", "cpu_nominal_quota": 1}
        result = self.digest.build_team_quota_desc(quota)
        # resource_flavor is NOT added when shape isn't mapped
        self.assertNotIn("resource_flavor", result)
        self.assertEqual(result["cpu_nominal_quota"], 1)

    def test_build_team_resource_flavor_desc(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        rf = {"name": "h100", "instance_type": "BM.GPU.H100.8"}
        out = self.digest.build_team_resource_flavor_desc(rf)
        self.assertEqual(out, {"name": "h100", "instance_type": "BM.GPU.H100.8"})

    def test_build_team_covered_resources(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        quotas = [{"cpu_nominal_quota": 1}, {"mem_nominal_quota": 4}, {"gpu_nominal_quota": 1}]
        out = []
        self.digest.build_team_covered_resources_desc(quotas, out)
        self.assertIn("cpu", out)
        self.assertIn("memory", out)
        self.assertIn("nvidia.com/gpu", out)

    def test_build_team_covered_resources_partial(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        quotas = [{"cpu_nominal_quota": 1}]
        out = []
        self.digest.build_team_covered_resources_desc(quotas, out)
        self.assertEqual(out, ["cpu"])

    def test_build_team_desc_populates_internals(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {}
        team_value = {"team_name": "MY-TEAM", "quotas": [{"shape_name": "x"}], "priority_threshold": 200}
        self.digest.build_team_desc(team_value, internals)
        self.assertEqual(internals["team_namespace_name"], "my-team-namespace")
        self.assertEqual(internals["cohort_name"], "my-team-cohort")
        self.assertEqual(internals["team_cluster_queue_name"], "my-team-cluster-queue")
        self.assertEqual(internals["team_local_queue_name"], "my-team-local-queue")
        self.assertEqual(internals["team_priority_class_name"], "my-team-priority-class")
        self.assertEqual(internals["priority_threshold"], 200)

    def test_build_team_info_desc(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {}
        self.digest.build_team_info_desc({"team_name": "info"}, internals)
        self.assertEqual(internals["team_namespace_name"], "info-namespace")
        self.assertEqual(internals["team_local_queue_name"], "info-local-queue")
        self.assertTrue(internals["recipe_use_team"])

    def test_build_node_autoscaling_internals_uses_defaults(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {}
        d = Digest()
        d.set_recipe({"recipe_node_pool_size": 5, "recipe_mode": "service", "deployment_name": "n", "recipe_id": "r"})
        d.build_node_autoscaling_internals(internals, {})
        # default fallback is the pool size
        self.assertEqual(internals["min_nodes"], 5)
        self.assertEqual(internals["max_nodes"], 5)

    def test_build_node_autoscaling_internals_uses_explicit_params(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {}
        d = Digest()
        d.set_recipe({"recipe_node_pool_size": 2, "recipe_mode": "service", "deployment_name": "n", "recipe_id": "r"})
        d.build_node_autoscaling_internals(internals, {"min_nodes": 1, "max_nodes": 10})
        self.assertEqual(internals["min_nodes"], 1)
        self.assertEqual(internals["max_nodes"], 10)

    def test_build_pod_autoscaling_internals_defaults(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {"recipe_service_name": "svc"}
        d = Digest()
        d.set_recipe({"recipe_replica_count": 2, "recipe_mode": "service", "deployment_name": "n", "recipe_id": "r"})
        d.build_pod_autoscaling_internals(internals, {})
        self.assertEqual(internals["scaler_type"], "prometheus")
        self.assertEqual(internals["min_replicas"], 2)
        self.assertEqual(internals["max_replicas"], 8)  # 2*4
        self.assertIn("query", internals)
        self.assertIn("scaling_threshold", internals)

    def test_build_pod_autoscaling_internals_with_overrides(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        internals = {"recipe_service_name": "svc"}
        d = Digest()
        d.set_recipe({"recipe_replica_count": 1, "recipe_mode": "service", "deployment_name": "n", "recipe_id": "r"})
        d.build_pod_autoscaling_internals(
            internals,
            {"min_replicas": 3, "max_replicas": 10, "scaling_threshold": 0.9, "scaler_type": "custom"},
        )
        self.assertEqual(internals["min_replicas"], 3)
        self.assertEqual(internals["max_replicas"], 10)
        self.assertEqual(internals["scaling_threshold"], 0.9)
        self.assertEqual(internals["scaler_type"], "custom")

    def test_build_liveness_startup_internals_invalid_probe(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import InvalidProbeTypeError

        d = Digest()
        d.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        with self.assertRaises(InvalidProbeTypeError):
            d.build_liveness_startup_internals({}, {}, probe="bogus")

    def test_build_liveness_startup_internals_all_probe_types(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        for probe in ("startup", "liveness", "readiness"):
            internals = {}
            d.build_liveness_startup_internals(internals, {}, probe=probe)
            # All probe key types should at least set scheme + port (from defaults)
            self.assertIn("scheme", internals)
            self.assertIn("port", internals)
            self.assertIn("failure_threshold", internals)

    def test_get_probe_variable_invalid_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        with self.assertRaises(ValueError):
            d.get_probe_variable("bad", "nonexistent")

    def test_add_rdma_env_invalid_shape_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import RecipeError

        d = Digest()
        d.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n", "recipe_node_shape": "BOGUS"})
        with self.assertRaises(RecipeError):
            d.add_rdma_env_to_recipe_env({})

    def test_get_pod_utility_image_uri(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.set_recipe(
            {
                "recipe_mode": "service",
                "recipe_id": "r",
                "deployment_name": "n",
                "recipe_node_shape": "VM.Standard.A1.Flex",
            }
        )
        uri = d.get_pod_utility_image_uri()
        # arm64 path includes the arm64 image name
        self.assertIn("pod-util-arm64", uri)

    def test_archive_property_removes_data(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.add_data("kept", 1)
        d.add_data("archived", "value")
        d.archive_property("archived")
        self.assertIsNone(d.get_data("archived"))
        self.assertEqual(d.get_data("kept"), 1)
        archives = d.get_archived_properties()
        self.assertEqual(archives[0]["archived"], "value")

    def test_recipe_needs_image_uri_modes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # team mode doesn't need image_uri
        d_team = Digest()
        d_team.set_recipe({"recipe_mode": "team", "recipe_id": "r", "deployment_name": "n"})
        self.assertFalse(d_team.recipe_needs_image_uri())
        # shared_node_pool mode doesn't need image_uri
        d_pool = Digest()
        d_pool.set_recipe({"recipe_mode": "shared_node_pool", "recipe_id": "r", "deployment_name": "n"})
        self.assertFalse(d_pool.recipe_needs_image_uri())
        # service mode does need it
        d_svc = Digest()
        d_svc.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        self.assertTrue(d_svc.recipe_needs_image_uri())

    def test_resolve_recipe_placeholders_calls_recursive(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = Digest()
        d.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        # Just confirm no error and recipe stays intact when no placeholders
        d.resolve_recipe_placeholders({})
        self.assertEqual(d.get_recipe()["recipe_id"], "r")


# ---------------------------------------------------------------------------
# ClusterInterface tests (lower-level helpers)
# ---------------------------------------------------------------------------


class ClusterInterfaceSimpleTests(unittest.TestCase):
    """Cover ClusterInterface helpers that don't require DB."""

    def setUp(self):
        # Reset class-level memoized state between tests.
        AvailabilityDomainCoordinator.availability_domains = None

    def test_select_cni_type(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cluster = Mock()
        cluster.cluster_pod_network_options = [Mock(cni_type="OCI_VCN_IP_NATIVE")]
        self.assertEqual(ClusterInterface.select_cni_type(cluster), "OCI_VCN_IP_NATIVE")

    def test_parse_oke_version_from_image_name_match(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        name = "Oracle-Linux-8.10-Gen2-GPU-2025.02.28-0-OKE-1.32.1-760"
        self.assertEqual(ComputeImageSelector.parse_oke_version_from_image_name(name), "v1.32.1")

    def test_parse_oke_version_from_image_name_no_match(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        name = "Oracle-Linux-7.9-2025.04.16-0"
        self.assertIsNone(ComputeImageSelector.parse_oke_version_from_image_name(name))

    def test_add_corrino_labels_strips_prefix(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        labels = {"corrino/recipe-id": "r1", "k8s.io/keep": "ignored"}
        target = {}
        ClusterInterface.add_corrino_labels(labels, target)
        self.assertEqual(target, {"recipe-id": "r1"})

    def test_add_corrino_labels_none_target_or_labels_returns(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # None args don't raise
        ClusterInterface.add_corrino_labels(None, {})
        ClusterInterface.add_corrino_labels({"corrino/x": "y"}, None)

    def test_get_all_service_objects_and_ingress_are_pass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # These are no-op stubs that return None.
        self.assertIsNone(ClusterInterface.get_all_service_objects())
        self.assertIsNone(ClusterInterface.get_all_ingress_objects())

    def test_check_node_labels_exist_missing_label(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertFalse(ClusterInterface.check_node_labels_exist({"a": "b"}, {}))

    def test_check_node_labels_exist_wrong_value(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertFalse(ClusterInterface.check_node_labels_exist({"a": "b"}, {"a": "x"}))

    def test_check_node_labels_exist_ok(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertTrue(ClusterInterface.check_node_labels_exist({"a": "b"}, {"a": "b", "extra": "v"}))

    def test_get_target_nodes_with_node_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_recipe_node_name.return_value = "node-x"
        cmd.get_recipe_node_pool_name.return_value = None
        self.assertEqual(ClusterInterface.get_target_nodes(cmd), [{"name": "node-x"}])

    @patch("api.control_plane.cluster.KubernetesDao.list_nodes")
    def test_get_target_nodes_with_pool_name(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node1 = Mock(metadata=Mock(name=None))
        node1.metadata.name = "n1"
        node2 = Mock(metadata=Mock(name=None))
        node2.metadata.name = "n2"
        mock_list.return_value = [node1, node2]

        cmd = Mock(spec=Digest)
        cmd.get_recipe_node_name.return_value = None
        cmd.get_recipe_node_pool_name.return_value = "my-pool"
        out = ClusterInterface.get_target_nodes(cmd)
        self.assertEqual(out, [{"name": "n1"}, {"name": "n2"}])

    def test_get_target_nodes_with_neither(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_recipe_node_name.return_value = None
        cmd.get_recipe_node_pool_name.return_value = None
        self.assertEqual(ClusterInterface.get_target_nodes(cmd), [])

    def test_apply_node_labels_none_labels_returns_true(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_internal_node_labels.return_value = None
        self.assertTrue(ClusterInterface.apply_node_labels(cmd))

    @patch("api.control_plane.cluster.KubernetesDao.update_node_labels")
    @patch.object(ClusterInterface, "get_target_nodes")
    def test_apply_node_labels_success(self, mock_targets, mock_update):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_targets.return_value = [{"name": "n1"}]
        # Returned node has metadata.labels matching what we asked for
        result_node = Mock()
        result_node.metadata.labels = {"a": "b"}
        mock_update.return_value = result_node

        cmd = Mock(spec=Digest)
        cmd.get_internal_node_labels.return_value = {"a": "b"}
        self.assertTrue(ClusterInterface.apply_node_labels(cmd))

    @patch("api.control_plane.cluster.KubernetesDao.update_node_labels")
    @patch.object(ClusterInterface, "get_target_nodes")
    def test_apply_node_labels_failure(self, mock_targets, mock_update):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_targets.return_value = [{"name": "n1"}]
        result_node = Mock()
        result_node.metadata.labels = {}  # missing the label
        mock_update.return_value = result_node

        cmd = Mock(spec=Digest)
        cmd.get_internal_node_labels.return_value = {"a": "b"}
        self.assertFalse(ClusterInterface.apply_node_labels(cmd))

    def test_check_mig_status_invalid_mode_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_shared_pool_mode.return_value = False
        cmd.is_update_mode.return_value = False
        with self.assertRaises(ControlPlaneError):
            ClusterInterface.check_mig_status(cmd)

    @patch.object(ClusterInterface, "check_mig_status_shared_pool_mode")
    def test_check_mig_status_shared_pool_dispatch(self, mock_shared):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_shared_pool_mode.return_value = True
        cmd.is_update_mode.return_value = False
        mock_shared.return_value = "ok"
        self.assertEqual(ClusterInterface.check_mig_status(cmd), "ok")
        mock_shared.assert_called_once_with(cmd)

    @patch.object(ClusterInterface, "check_mig_update_status")
    def test_check_mig_status_update_dispatch(self, mock_update):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_shared_pool_mode.return_value = False
        cmd.is_update_mode.return_value = True
        mock_update.return_value = "u"
        self.assertEqual(ClusterInterface.check_mig_status(cmd, retries=3), "u")
        mock_update.assert_called_once_with(cmd, 3)

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.get_oke_cluster")
    def test_is_enhanced_cluster_true(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = Mock(type="ENHANCED_CLUSTER")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.cluster"
        self.assertTrue(ClusterAutoscalerAddon.is_enhanced_cluster(cmd))

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.get_oke_cluster")
    def test_is_enhanced_cluster_false(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = Mock(type="BASIC_CLUSTER")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.cluster"
        self.assertFalse(ClusterAutoscalerAddon.is_enhanced_cluster(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_deleted_no_pool_id(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = None
        self.assertTrue(ClusterInterface.is_node_pool_deleted(cmd))
        mock_get.assert_not_called()

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_deleted_deleted_state(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = Mock(lifecycle_state="DELETED", lifecycle_details="")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        self.assertTrue(ClusterInterface.is_node_pool_deleted(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_deleted_deleting_state(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = Mock(lifecycle_state="DELETING", lifecycle_details="")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        self.assertFalse(ClusterInterface.is_node_pool_deleted(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_deleted_unexpected_state_raises(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import DecommissioningError

        mock_get.return_value = Mock(lifecycle_state="FAILED", lifecycle_details="boom")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        with self.assertRaises(DecommissioningError):
            ClusterInterface.is_node_pool_deleted(cmd)

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_deleted_not_found_returns_true(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import OCINotFoundError

        mock_get.side_effect = OCINotFoundError("missing")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        self.assertTrue(ClusterInterface.is_node_pool_deleted(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_ready_active_path(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node_pool = Mock(lifecycle_state="ACTIVE", lifecycle_details="ok", nodes=[])
        mock_get.return_value = node_pool
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        # No nodes → all ready
        self.assertTrue(ClusterInterface.is_node_pool_ready(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_ready_creating(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = Mock(lifecycle_state="CREATING", lifecycle_details="")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        self.assertFalse(ClusterInterface.is_node_pool_ready(cmd))

    @patch("api.control_plane.cluster.OciContainerEngineDao.get_node_pool")
    def test_is_node_pool_ready_unexpected(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import ProvisioningError

        mock_get.return_value = Mock(lifecycle_state="FAILED", lifecycle_details="boom")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ocid.np"
        with self.assertRaises(ProvisioningError):
            ClusterInterface.is_node_pool_ready(cmd)

    def test_are_all_nodes_ready_all_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node_pool = Mock(nodes=[Mock(lifecycle_state="ACTIVE"), Mock(lifecycle_state="ACTIVE")])
        cmd = Mock(spec=Digest)
        self.assertTrue(ClusterInterface.are_all_nodes_in_node_pool_ready(cmd, node_pool))

    def test_are_all_nodes_ready_skips_deleted(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node_pool = Mock(nodes=[Mock(lifecycle_state="DELETED"), Mock(lifecycle_state="ACTIVE")])
        cmd = Mock(spec=Digest)
        self.assertTrue(ClusterInterface.are_all_nodes_in_node_pool_ready(cmd, node_pool))

    def test_are_all_nodes_ready_other_state_not_ready(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node_pool = Mock(nodes=[Mock(lifecycle_state="CREATING")])
        cmd = Mock(spec=Digest)
        self.assertFalse(ClusterInterface.are_all_nodes_in_node_pool_ready(cmd, node_pool))

    def test_archive_node_pool_create_request_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        ClusterInterface.archive_node_pool_create_request_id(cmd)
        cmd.archive_property.assert_called_once_with("node_pool_create_request_id")

    def test_select_cloudinit_script_base64_encoded(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with patch("api.control_plane.cluster.FileUtil.read_contents", return_value="echo hi"):
            result = ClusterInterface.select_cloudinit_script_base64_encoded()
            self.assertEqual(base64.b64decode(result).decode("utf-8"), "echo hi")

    def test_availability_domains_nominate_and_track(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import ProvisioningNoCapacityInAnyAvailDomainError

        cmd = Digest()
        # Pre-populate the class-level cache so we don't hit ComputeInterface.
        ad1 = Mock(name="ad1")
        ad1.name = "AD-1"
        ad2 = Mock(name="ad2")
        ad2.name = "AD-2"
        AvailabilityDomainCoordinator.availability_domains = [ad1, ad2]

        # First nomination: AD-1
        self.assertEqual(AvailabilityDomainCoordinator.nominate_availability_domain(cmd), "AD-1")
        self.assertEqual(AvailabilityDomainCoordinator.get_nominated_availability_domain(cmd), "AD-1")
        self.assertTrue(AvailabilityDomainCoordinator.has_untried_availability_domains_nominations(cmd))
        # Second nomination: AD-2
        self.assertEqual(AvailabilityDomainCoordinator.nominate_availability_domain(cmd), "AD-2")
        self.assertEqual(AvailabilityDomainCoordinator.get_nominated_availability_domain(cmd), "AD-2")
        self.assertFalse(AvailabilityDomainCoordinator.has_untried_availability_domains_nominations(cmd))
        # Third: no more
        with self.assertRaises(ProvisioningNoCapacityInAnyAvailDomainError):
            AvailabilityDomainCoordinator.nominate_availability_domain(cmd)

    def test_mark_nominated_availability_domain_as_successful(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        ad1 = Mock(name="ad1")
        ad1.name = "AD-X"
        AvailabilityDomainCoordinator.availability_domains = [ad1]
        AvailabilityDomainCoordinator.nominate_availability_domain(cmd)
        AvailabilityDomainCoordinator.mark_nominated_availability_domain_as_successful(cmd)
        resource = AvailabilityDomainCoordinator.get_availability_domain_resource(cmd)
        self.assertTrue(resource[0].get("successful"))

    @patch("api.control_plane.cluster.KubernetesDao.add_prometheus_target_to_configmap")
    @patch("api.control_plane.cluster.KubernetesDao.restart_deployment")
    def test_update_prometheus_configmap_add(self, mock_restart, mock_add):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_internals.return_value = {"recipe_service_name": "svc-x"}
        ClusterInterface.update_prometheus_configmap(cmd, remove=False)
        mock_add.assert_called_once()
        mock_restart.assert_called_once()

    @patch("api.control_plane.cluster.KubernetesDao.remove_prometheus_target_from_configmap")
    @patch("api.control_plane.cluster.KubernetesDao.restart_deployment")
    def test_update_prometheus_configmap_remove(self, mock_restart, mock_remove):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_internals.return_value = {"recipe_service_name": "svc-x"}
        ClusterInterface.update_prometheus_configmap(cmd, remove=True)
        mock_remove.assert_called_once()
        mock_restart.assert_called_once()

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.install_autoscaler_addon")
    def test_install_cluster_autoscaler_addon_short_circuit(self, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "existing-id"
        ClusterAutoscalerAddon.install_cluster_autoscaler_addon(cmd)
        mock_install.assert_not_called()

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.install_autoscaler_addon")
    def test_install_cluster_autoscaler_addon_executes(self, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        wr = Mock(id="req-1")
        mock_install.return_value = wr
        cmd = Mock(spec=Digest)
        cmd.get_data.side_effect = lambda k, required=False: {"cluster_autoscaler_install_request_id": None}.get(
            k, "default-val"
        )
        cmd.get_internals.return_value = {"min_nodes": 1, "max_nodes": 5}
        cmd.is_directive_decommission.return_value = False
        ClusterAutoscalerAddon.install_cluster_autoscaler_addon(cmd)
        mock_install.assert_called_once()
        cmd.add_data.assert_any_call("cluster_autoscaler_install_request_id", "req-1")

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.get_oke_work_request")
    def test_is_autoscaler_addon_complete_in_progress(self, mock_wr):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_wr.return_value = Mock(resources=[Mock(identifier="ClusterAutoscaler", action_type="IN_PROGRESS")])
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "req-1"
        self.assertFalse(ClusterAutoscalerAddon.is_autoscaler_addon_complete(cmd))

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.get_oke_work_request")
    def test_is_autoscaler_addon_complete_created(self, mock_wr):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_wr.return_value = Mock(resources=[Mock(identifier="ClusterAutoscaler", action_type="CREATED")])
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "req-1"
        self.assertTrue(ClusterAutoscalerAddon.is_autoscaler_addon_complete(cmd))

    @patch("api.control_plane.cluster_interface.cluster_autoscaler.OciContainerEngineDao.get_oke_work_request")
    def test_is_autoscaler_addon_complete_unknown_raises(self, mock_wr):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.exceptions import UnknownClusterAutoscalerStatusError

        mock_wr.return_value = Mock(resources=[Mock(identifier="ClusterAutoscaler", action_type="BOGUS")])
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "req-1"
        with self.assertRaises(UnknownClusterAutoscalerStatusError):
            ClusterAutoscalerAddon.is_autoscaler_addon_complete(cmd)

    @patch("api.control_plane.cluster.OciContainerEngineDao.delete_node_pool")
    def test_delete_node_pool_if_needed_already_requested(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        # The first get_data call is for node_pool_delete_request_id, which exists.
        cmd.get_data.side_effect = ["existing-req-id", "ignored"]
        ClusterInterface.delete_node_pool_if_needed(cmd)
        mock_delete.assert_not_called()

    @patch("api.control_plane.cluster.OciContainerEngineDao.delete_node_pool")
    def test_delete_node_pool_if_needed_no_pool_id(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_data.side_effect = [None, None]  # no delete req, no pool id
        cmd.get_canonical_name.return_value = "n"
        cmd.get_uuid.return_value = "u"
        ClusterInterface.delete_node_pool_if_needed(cmd)
        mock_delete.assert_not_called()

    @patch("api.control_plane.cluster.OciContainerEngineDao.delete_node_pool")
    def test_delete_node_pool_if_needed_executes(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        wr = Mock(id="wr-1")
        mock_delete.return_value = wr
        cmd = Mock(spec=Digest)
        cmd.get_data.side_effect = [None, "pool-id"]
        ClusterInterface.delete_node_pool_if_needed(cmd)
        mock_delete.assert_called_once_with(node_pool_id="pool-id")
        cmd.add_data.assert_any_call("node_pool_delete_request_id", "wr-1")

    @patch("api.control_plane.cluster.KubernetesDao.get_cluster_scoped_custom_object")
    def test_are_all_resource_flavors_deployed_true(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = {"kind": "ResourceFlavor"}
        cmd = Mock(spec=Digest)
        self.assertTrue(ClusterInterface.are_all_resource_flavors_deployed(cmd))

    @patch("api.control_plane.cluster.KubernetesDao.get_cluster_scoped_custom_object")
    def test_are_all_resource_flavors_deployed_missing_returns_false(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.client.rest import ApiException

        mock_get.side_effect = ApiException(status=404, reason="Not Found")
        cmd = Mock(spec=Digest)
        self.assertFalse(ClusterInterface.are_all_resource_flavors_deployed(cmd))

    @patch("api.control_plane.cluster.KubernetesDao.get_cluster_scoped_custom_object")
    def test_are_all_resource_flavors_deployed_other_error_propagates(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.client.rest import ApiException

        mock_get.side_effect = ApiException(status=500, reason="Server Error")
        cmd = Mock(spec=Digest)
        with self.assertRaises(ApiException):
            ClusterInterface.are_all_resource_flavors_deployed(cmd)

    @patch("api.control_plane.cluster.KubernetesDao.get_priority_class")
    def test_is_priority_class_deployed(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = {"metadata": {"name": "x-priority-class"}}
        cmd = Mock(spec=Digest)
        cmd.get_team_name.return_value = "x"
        self.assertTrue(ClusterInterface.is_priority_class_deployed(cmd))

        mock_get.return_value = None
        self.assertFalse(ClusterInterface.is_priority_class_deployed(cmd))

    def test_build_storage_volume_handle_no_file_systems(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_internals.return_value = {}
        self.assertIsNone(ClusterInterface.build_storage_volume_handle(cmd))

    def test_is_job_healthy_succeeded_no_failures(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resource = {"kind": "Job", "name": "test-job"}
        status = Mock(active=None, failed=None, succeeded=1, terminating=None, conditions=None)
        summary = []
        result = ClusterInterface.is_job_healthy(summary, resource, status)
        self.assertTrue(result)
        self.assertEqual(resource["is_succeeded"], 1)
        self.assertEqual(resource["healthy"], True)

    def test_is_job_healthy_with_failures(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resource = {"kind": "Job", "name": "bad-job"}
        cond = Mock()
        cond.type = "Failed"
        cond.message = "msg"
        cond.reason = "r"
        status = Mock(active=None, failed=1, succeeded=None, terminating=None, conditions=[cond])
        summary = []
        result = ClusterInterface.is_job_healthy(summary, resource, status)
        self.assertFalse(result)
        self.assertEqual(len(summary), 1)
        self.assertEqual(len(resource["conditions"]), 1)

    def test_is_resource_healthy_no_errors_no_conditions(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resource = {"kind": "Deployment", "name": "x"}
        summary = []
        status = Mock(conditions=None)
        is_h = ClusterInterface.is_resource_healthy(summary, resource, status, None)
        self.assertTrue(is_h)
        self.assertTrue(resource["healthy"])

    def test_is_resource_healthy_object_conditions_true(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cond = Mock(type="Available", status="True", message="m", reason="r")
        resource = {"kind": "Deployment", "name": "x"}
        summary = []
        is_h = ClusterInterface.is_resource_healthy(summary, resource, Mock(conditions=[cond]), None)
        self.assertTrue(is_h)

    def test_is_resource_healthy_object_conditions_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cond = Mock(type="Available", status="False", message="m", reason="r")
        resource = {"kind": "Deployment", "name": "x"}
        summary = []
        is_h = ClusterInterface.is_resource_healthy(summary, resource, Mock(conditions=[cond]), None)
        self.assertFalse(is_h)
        self.assertEqual(len(summary), 1)

    def test_is_resource_healthy_dict_status_path(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resource = {"kind": "Q", "name": "y"}
        summary = []
        status = {"conditions": [{"type": "Ready", "status": "True", "message": "ok", "reason": "ok"}]}
        is_h = ClusterInterface.is_resource_healthy(summary, resource, status, None)
        self.assertTrue(is_h)

    def test_is_resource_healthy_with_errors(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resource = {"kind": "Deployment", "name": "x"}
        summary = []
        is_h = ClusterInterface.is_resource_healthy(summary, resource, Mock(conditions=None), "an-error")
        self.assertFalse(is_h)

    def test_is_manifest_job_completed_short_circuits(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = False
        # First short-circuit when not deployed
        self.assertTrue(ClusterInterface.is_manifest_job_completed(cmd, "ctx"))

    def test_is_manifest_job_completed_dry_run(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = True
        self.assertTrue(ClusterInterface.is_manifest_job_completed(cmd, "ctx"))

    def test_is_manifest_job_completed_no_resources(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = False
        cmd.get_context_data.return_value = None
        cmd.get_uuid.return_value = "u"
        self.assertTrue(ClusterInterface.is_manifest_job_completed(cmd, "ctx"))

    def test_monitor_manifest_health_short_circuits_not_deployed(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = False
        self.assertTrue(ClusterInterface.monitor_manifest_health(cmd, "ctx"))

    def test_monitor_manifest_health_dry_run(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = True
        self.assertTrue(ClusterInterface.monitor_manifest_health(cmd, "ctx"))

    def test_monitor_manifest_health_no_resources(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = False
        cmd.get_context_data.return_value = None
        cmd.get_uuid.return_value = "u"
        self.assertTrue(ClusterInterface.monitor_manifest_health(cmd, "ctx"))

    def test_monitor_kubernetes_deployment_short_circuits(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = False
        self.assertTrue(ClusterInterface.monitor_kubernetes_deployment(cmd, "ctx"))

        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = True
        self.assertTrue(ClusterInterface.monitor_kubernetes_deployment(cmd, "ctx"))

    def test_monitor_kubernetes_deployment_no_resources(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.is_manifest_deployed.return_value = True
        cmd.is_dry_run.return_value = False
        cmd.get_context_data.return_value = None
        cmd.get_uuid.return_value = "u"
        self.assertTrue(ClusterInterface.monitor_kubernetes_deployment(cmd, "ctx"))

    @patch("api.control_plane.cluster.KubernetesDao.get_pod_list_by_label_selector")
    def test_check_kubernetes_deployment_pods_no_container_statuses(self, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pod = Mock()
        pod.metadata.name = "p1"
        pod.status.container_statuses = None
        mock_pods.return_value = [pod]
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "u"
        self.assertFalse(ClusterInterface.check_kubernetes_deployment_pods(cmd, "n", "ns"))

    @patch("api.control_plane.cluster.KubernetesDao.get_pod_list_by_label_selector")
    def test_check_kubernetes_deployment_pods_all_ready(self, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cs = Mock(ready=True, started=True)
        pod = Mock()
        pod.metadata.name = "p1"
        pod.status.container_statuses = [cs]
        mock_pods.return_value = [pod]
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "u"
        self.assertTrue(ClusterInterface.check_kubernetes_deployment_pods(cmd, "n", "ns"))

    @patch("api.control_plane.cluster.KubernetesDao.get_pod_list_by_label_selector")
    def test_check_kubernetes_deployment_pods_one_not_ready(self, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cs = Mock(ready=False, started=True)
        pod = Mock()
        pod.metadata.name = "p1"
        pod.status.container_statuses = [cs]
        mock_pods.return_value = [pod]
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "u"
        self.assertFalse(ClusterInterface.check_kubernetes_deployment_pods(cmd, "n", "ns"))

    def test_get_control_plane_response_string_message_trimmed_at_opc_request_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        msg = "Out of host capacity for shape opc-request-id 12345"
        result = ClusterInterface.get_control_plane_response(cmd=cmd, message=msg)
        # The OOC branch returns a ProvisioningNoHostCapacityError.
        from api.exceptions import ProvisioningNoHostCapacityError

        self.assertIsInstance(result, ProvisioningNoHostCapacityError)

    def test_get_control_plane_response_non_string_message_coerced(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        # A non-string message (e.g. an exception object) used to crash with
        # AttributeError on .find(); coerced to str before any string ops now.
        ClusterInterface.get_control_plane_response(cmd=cmd, message=RuntimeError("boom"))
