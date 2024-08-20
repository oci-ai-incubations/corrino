# import time
# from unittest import skip
# from django.test import TestCase
# from api.cmd import CorrinoCmd
# from api.handlers.recipe_job_cleanup_handlers import RecipeCleanupJobHandler
# from api.handlers.recipe_job_handlers import RecipeJobMonitoringHandler, \
#     RecipeJobDeployHandler, RecipeJobDeploymentDeletionHandler
# from api.handlers.recipe_service_handlers import RecipeServiceDeployHandler, RecipeServiceDecommissionHandler
# from utils import CmdUtil
# import logging
#
# logger = logging.getLogger("test")
#
# # ------------------------------------------------------
# # ------------------------------------------------------
#
# # echo_recipe_properties_OLD = {
# #
# #     "recipe_type": "inferencing",
# #     "recipe_name": "Test Recipe For Llama2B",
# #     "recipe_image_uri": 'hashicorp/http-echo',
# #     "recipe_replica_count": "1",
# #     "recipe_node_shape": "VM.Standard.A1.Flex",
# #     "recipe_node_architecture": "arm64",
# #
# #     "recipe_resources_enabled": True,
# #     "recipe_gpu_count": None,
# #     "recipe_cpu_count": "1",
# #     "recipe_ephemeral_storage_size": "10gi",
# #
# #     # "recipe_container_command": ["python","whatever.py"],
# #     "recipe_container_command_args": "-text=echo1",
# #     "recipe_container_port": "5678",
# #     "recipe_container_memory_size": "50Gi",
# #
# #     "input_volume_name": None,
# #     "input_volume_size": "100Gi",
# #     "input_volume_mount": "/input/models",
# #     "input_volume_bucket": "model_bucket_in",
# #     "input_volume_object": None,
# #
# #     "output_volume_name": None,
# #     "output_volume_size": "500Gi",
# #     "output_volume_mount": "/output/models",
# #     "output_volume_bucket": "model_bucket_out",
# #
# #     "init_container_name": None,
# #     "init_container_command_args": None,
# #
# #     "k8s_template_name": "echo_service_template.yaml"
# # }
#
# echo_recipe_properties = {
#
#     "recipe_mode": "service",
#     "deployment_name": "Echo Recipe",
#     "recipe_image_uri": "hashicorp/http-echo",
#     "recipe_container_command_args": [
#         "-text=echo1"
#     ],
#     "recipe_container_port": "5678",
#     "recipe_replica_count": 1,
#     "recipe_node_shape": "VM.Standard.A1.Flex",
#     "isFlexibleShape": True,
#     "recipe_flex_shape_ocpu_count": 1,
#     "recipe_flex_shape_memory_size_in_gbs": 100,
#     "input_block_volume_mount_location": "/input/models",
#     "input_object_storage_bucket_namespace": "nmobsa",
#     "input_object_storage_bucket": "corrino-input-bucket",
#     "input_block_volume_size_in_gbs": 50,
#     "output_block_volume_size_in_gbs": 50,
#     "output_block_volume_mount_location": "/output/models",
#     "output_object_storage_bucket_namespace": "nmobsa",
#     "output_volume_object_storage_bucket": "corrino-output-bucket",
# }
#
#
# # Ampere Inferencing Node Shape Requirements:
# # This worked on nmobsa
# # Shape configuration
# # Shape: VM.Standard.A1.Flex
# # OCPU count: 64
# # Memory (GB): 360
#
# ampere_service_recipe = {
#
#     "recipe_mode": "service",
#     "deployment_name": "Inferencing Recipe",
#     "recipe_image_uri": 'ghcr.io/amperecomputingai/llama.cpp:1.2.0',
#     "recipe_container_command_args":  ["pwd; ls -al; ./server -m /input/models/llama-2-7b-chat.Q4_K_M.gguf -c 512 --host 0.0.0.0 --port 8084"],
#     "recipe_container_port": "8084",
#     "recipe_replica_count": 1,
#     "recipe_node_shape": "VM.Standard.A1.Flex",
#     "isFlexibleShape": True,
#     "recipe_flex_shape_ocpu_count": 1,
#     "recipe_flex_shape_memory_size_in_gbs": 100,
#     "input_block_volume_mount_location": "/input/models",
#     "input_object_storage_bucket_namespace": "nmobsa",
#     "input_object_storage_bucket": "corrino-input-bucket",
#     "input_block_volume_size_in_gbs": 50,
#     "output_block_volume_size_in_gbs": 50,
#     "output_block_volume_mount_location": "/output/models",
#     "output_object_storage_bucket_namespace": "nmobsa",
#     "output_volume_object_storage_bucket": "corrino-output-bucket",
#     "node_selector_arch": "arm64"
# }
#
#
# # ampere_inferencing_recipe_properties = {
# #
# #     "recipe_type": "inferencing",
# #     "recipe_name": "Corrino Recipe Inference Ampere",
# #     "recipe_image_uri": 'ghcr.io/amperecomputingai/llama.cpp:1.2.0',
# #     "recipe_replica_count": "1",
# #     "recipe_node_shape": "VM.Standard.A1.Flex",
# #     "recipe_node_architecture": "arm64",
# #
# #     "recipe_resources_enabled": False,
# #     "recipe_gpu_count": None,
# #     "recipe_cpu_count": "32",
# #     "recipe_ephemeral_storage_size": None,
# #
# #     "recipe_container_command": ["/bin/sh","-c"],
# #     "recipe_container_command_args": ["pwd; ls -al; ./server -m /models/model.gguf -c 512 --host 0.0.0.0 --port 8084"],
# #     # "recipe_container_command_args": ["pwd; ls -al; ./server -m /input/models/llama-2-7b-chat.Q4_K_M.gguf -c 512 --host 0.0.0.0 --port 8084"],
# #     "recipe_container_port": "8084",
# #     "recipe_container_memory_size": "310Gi",
# #
# #     # "input_volume_size": "500Gi",
# #     "input_volume_size": "100Gi",
# #     "input_volume_mount": "/models",
# #     # "input_volume_mount": "/input/models",
# #     "input_volume_bucket": "corrino-input-bucket",
# #     "input_volume_object": None,
# #
# #     "output_volume_enabled": False,
# #     # "output_volume_size": "500Gi",
# #     # "output_volume_mount": "/output/models",
# #     # "output_volume_bucket": "corrino-output-bucket",
# #
# #     "corrino_util_image_uri": "iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli",
# #     "init_container_command": ["/bin/sh","-c"],
# #     "init_container_args": ["oci os object get --bucket-name corrino-input-bucket --name llama-2-7b-chat.Q4_K_M.gguf --file /oracle/models/model.gguf"],
# #     # "init_container_args": ["oci os object bulk-download --bucket-name corrino-input-bucket --dest-dir /oracle/input/models/"],
# #     # "init_container_args": ["uname -a; pwd"],
# #
# #     "k8s_template_name": "recipe_inferencing_service_template.yaml",
# # }
#
# # job_lifecycle_test_properties = {
# #
# #     "recipe_type": "inferencing",
# #     "recipe_name": "Corrino Recipe Inference Ampere",
# #     "recipe_image_uri": 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli',
# #     "recipe_replica_count": "1",
# #     "recipe_node_shape": "VM.Standard.A1.Flex",
# #     "recipe_node_architecture": "arm64",
# #
# #     "recipe_resources_enabled": False,
# #     "recipe_gpu_count": None,
# #     "recipe_cpu_count": "32",
# #     "recipe_ephemeral_storage_size": None,
# #
# #     "recipe_container_command": ["/bin/sh","-c"],
# #     "recipe_container_command_args": ["pwd; ls -al; oci os ns get-metadata; env > /output/models/env.out; sleep 10"],
# #     "recipe_container_port": "8084",
# #     "recipe_container_memory_size": "10Gi",
# #
# #     "input_volume_size": "50Gi",
# #     "input_volume_mount": "/input/models",
# #     "input_volume_bucket": "corrino-input-bucket",
# #     "input_volume_object": None,
# #
# #     "output_volume_enabled": True,
# #     "output_volume_size": "50Gi",
# #     "output_volume_mount": "/output/models",
# #     "output_volume_bucket": "corrino-output-bucket",
# #
# #     "corrino_util_image_uri": "iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli",
# #     "init_container_command": ["/bin/sh","-c"],
# #     "init_container_args": ["oci os object bulk-download --bucket-name corrino-input-bucket --dest-dir /oracle/input/models/"],
# # }
#
# cli_job_recipe = {
#
#     "recipe_mode": "job",
#     "deployment_name": "CLI Job",
#     "recipe_image_uri": 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli',
#     "recipe_container_command": ["/bin/sh","-c"],
#     "recipe_container_command_args": ["pwd; ls -al; oci os ns get-metadata; env > /output/models/env.out; sleep 10"],
#     "recipe_container_port": "8084",
#     "recipe_replica_count": 1,
#     "recipe_node_shape": "VM.Standard.A1.Flex",
#     "isFlexibleShape": True,
#     "recipe_flex_shape_ocpu_count": 1,
#     "recipe_flex_shape_memory_size_in_gbs": 100,
#     "input_block_volume_mount_location": "/input/models",
#     "input_object_storage_bucket_namespace": "nmobsa",
#     "input_object_storage_bucket": "corrino-input-bucket",
#     "input_block_volume_size_in_gbs": 50,
#     "output_block_volume_size_in_gbs": 50,
#     "output_block_volume_mount_location": "/output/models",
#     "output_object_storage_bucket_namespace": "nmobsa",
#     "output_volume_object_storage_bucket": "corrino-output-bucket",
#     "node_selector_arch": "arm64"
# }
#
#
# # # @skip('skip / DumpRecipeTests')
# # class DumpRecipeTests(TestCase):
# #
# #     def test_recipe_output(self):
# #         """
# #         """
# #         logger.info(self._testMethodName)
# #
# #         json_string = JsonUtil.dumps(echo_recipe_properties)
# #         logger.info(json_string)
# #
# #         json_string = JsonUtil.dumps(ampere_inferencing_recipe_properties)
# #         logger.info(json_string)
# #
#
# # ------------------------------------------------------
# # ------------------------------------------------------
#
#
# # @skip('skip / RecipeLifecycleTests')
# class RecipeLifecycleTests(TestCase):
#
#     @skip('skip / test_echo_service')
#     def test_echo_service(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=False)
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(echo_recipe_properties)
#         cmd.set_manifest_type(context_key="primary", manifest_type='deployment')
#         cmd.set_template_name(context_key="primary", name='echo_service_template.yaml')
#
#         is_success = RecipeServiceDeployHandler.handle_step(cmd=cmd)
#
#         logger.info(CmdUtil.to_json(cmd))
#         self.assertTrue(is_success, 'handler returns True if successful')
#
#         logger.info('sleeping ...')
#         time.sleep(5)
#
#         is_success = RecipeServiceDecommissionHandler.handle_step(cmd=cmd)
#
#         logger.info(CmdUtil.to_json(cmd))
#         self.assertTrue(is_success, 'handler returns True if successful')
#
#
#
#
#     @skip('skip / test_ampere_recipe_cycle')
#     def test_ampere_recipe_cycle(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=False)
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(ampere_service_recipe)
#         cmd.set_manifest_type(context_key="primary", manifest_type='deployment')
#         cmd.set_template_name(context_key="primary", name='recipe_service_template.yaml')
#
#         is_success = RecipeServiceDeployHandler.handle_step(cmd=cmd)
#
#         logger.info(CmdUtil.to_json(cmd))
#         self.assertTrue(is_success, 'handler returns True if successful')
#
#         logger.info('sleeping ...')
#         time.sleep(15)
#
#         is_success = RecipeServiceDecommissionHandler.handle_step(cmd=cmd)
#
#         logger.info(CmdUtil.to_json(cmd))
#         self.assertTrue(is_success, 'handler returns True if successful')
#
#
#     @skip('skip / test_cli_recipe_cycle')
#     def test_cli_recipe_cycle(self):
#         """
#         """
#
#         logger.info(self._testMethodName)
#         logging.info(f'this is a long-running integration test -- expect a few minutes ')
#
#         cmd = CorrinoCmd(dry_run=False)
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(cli_job_recipe)
#         cmd.set_manifest_type(context_key="primary", manifest_type='job')
#         cmd.set_template_name(context_key="primary", name='recipe_job_template.yaml')
#
#         RecipeJobDeployHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#         passes = 15
#
#         while passes:
#             logging.info(f'waiting for job to complete ... {passes}')
#             time.sleep(15)
#             completed = RecipeJobMonitoringHandler.handle_step(cmd=cmd)
#             if completed is True:
#                 break
#             passes -= 1
#
#         self.assertTrue(passes > 0)
#
#         logger.info(CmdUtil.to_json(cmd))
#
#         # with same command, change context and manifest
#
#         cmd.set_manifest_type(context_key="cleanup", manifest_type='job')
#         cmd.set_template_name(context_key="cleanup", name='cleanup_job_template.yaml')
#         cmd.get_recipe()['cleanup_job_node_selector_arch'] = 'arm64'
#         cmd.get_recipe()['cleanup_job_image_uri'] = 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli'
#
#
#         RecipeCleanupJobHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#         RecipeJobDeploymentDeletionHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#
# # ------------------------------------------------------
# # ------------------------------------------------------
#
#
