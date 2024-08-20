from django.test import TestCase
from api.cmd import CorrinoCmd
from api.handlers.recipe_job_handlers import RecipeJobDeployHandler
from utils import CmdUtil
import logging

logger = logging.getLogger("test")

# ------------------------------------------------------
# ------------------------------------------------------


contract_example = {
    "recipe_mode": "service",
    "deployment_name": "Ampere A1 Test",
    "recipe_image_uri": "ghcr.io/amperecomputingai/llama.cpp:1.2.0",
    "recipe_replica_count": 1,
    "recipe_node_shape": "VM.Standard.A1.Flex",
    "recipe_container_command_use_shell" : True,
    "recipe_container_command_args": [
        "pwd; ls -al; ./server"
    ],
    "recipe_container_port": "8084",
    "isFlexibleShape": True,
    "recipe_flex_shape_ocpu_count": 1,
    "recipe_flex_shape_memory_size_in_gbs": 100,
    "input_block_volume_mount_location": "/input/models",
    "input_object_storage_bucket_namespace": "nmobsa",
    "input_object_storage_bucket": "corrino-input-bucket",
    "input_block_volume_size_in_gbs": 50,
    "output_block_volume_size_in_gbs": 50,
    "output_block_volume_mount_location": "/output/models",
    "output_object_storage_bucket_namespace": "nmobsa",
    "output_volume_object_storage_bucket": "corrino-output-bucket",
}


# # @skip('skip / RecipeJobLifecycleTests')
# class YamlTemplateTests(TestCase):
#
#     # @skip('skip / test_echo_service_template_rendering')
#     def test_echo_service_template_rendering(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=True)
#
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(contract_example)
#
#         cmd.set_manifest_type(context='dry-run', manifest_type='service')
#         cmd.set_template_name(context='dry-run', name= 'echo_service_template.yaml')
#
#         RecipeJobDeployHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#     # @skip('skip / test_recipe_service_template_rendering')
#     def test_recipe_service_template_rendering(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=True)
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(contract_example)
#
#         cmd.set_manifest_type(context='dry-run', manifest_type='service')
#         cmd.set_template_name(context='dry-run', name='echo_service_template.yaml')
#
#         RecipeJobDeployHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#     # @skip('skip / test_recipe_job_template_rendering')
#     def test_recipe_job_template_rendering(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=True)
#
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(contract_example)
#
#         cmd.set_manifest_type(context='dry-run', manifest_type='job')
#         cmd.set_template_name(ontext='dry-run', name='recipe_job_template.yaml')
#
#         RecipeJobDeployHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))
#
#     # @skip('skip / test_cleanup_job_template_rendering')
#     def test_cleanup_job_template_rendering(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = CorrinoCmd(dry_run=True)
#
#         cmd.set_canonical_name(self._testMethodName)
#         cmd.set_recipe(contract_example)
#
#         cmd.set_manifest_type(context='dry-run', manifest_type='job')
#         cmd.set_template_name(ontext='dry-run', name='cleanup_job_template.yaml')
#
#         RecipeJobDeployHandler.handle_step(cmd=cmd)
#         logger.info(CmdUtil.to_json(cmd))

# ------------------------------------------------------
# ------------------------------------------------------
