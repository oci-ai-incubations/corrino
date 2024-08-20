# import logging
# import time
# from unittest import skip
#
# from django.test import TestCase
#
# from api.control_plane.manager import ControlPlaneManager
# from api.models import Deployment
# from utils import Cmd, CmdUtil
# # from journal.models import Journal
# from utils.utils_json import JsonUtil
#
# logger = logging.getLogger("test")
#
# recipe_properties = {
#     "recipe_directive": "commission",
#     "recipe_type": "inferencing",
#     "recipe_name": "Test Recipe For Llama2B",
#     "recipe_image_uri": 'hashicorp/http-echo',
#     "recipe_replica_count": "1",
#     "recipe_node_shape": "VM.Standard.A1.Flex",
#     "recipe_node_architecture": "arm64",
#
#     "recipe_resources_enabled": True,
#     "recipe_gpu_count": None,
#     "recipe_cpu_count": "1",
#     "recipe_ephemeral_storage_size": "10gi",
#
#     # "recipe_container_command": ["python","whatever.py"],
#     "recipe_container_command_args": "-text=echo1",
#     "recipe_container_port": "5678",
#     "recipe_container_memory_size": "50Gi",
#
#     "input_volume_name": None,
#     "input_volume_size": "100Gi",
#     "input_volume_mount": "/input/models",
#     "input_volume_bucket": "model_bucket_in",
#     "input_volume_object": None,
#
#     "output_volume_name": None,
#     "output_volume_size": "500Gi",
#     "output_volume_mount": "/output/models",
#     "output_volume_bucket": "model_bucket_out",
#
#     "init_container_name": None,
#     "init_container_command_args": None,
#
#     "k8s_template_name": "echo_service_template.yaml",
# }
#
#
#
# @skip('skip / ControlPlaneTest')
# class ControlPlaneBasicTests(TestCase):
#     """
#     """
#
#     def test_create_recipe(self):
#
#         logger.info(self._testMethodName)
#         recipe_string = JsonUtil.dumps(recipe_properties)
#
#         command1 = ControlPlaneManager.create_recipe(recipe_string=recipe_string)
#         uuid = command1.get_data('uuid')
#
#         command2 = ControlPlaneManager.get_recipe(uuid=uuid)
#         self.assertEqual(command1.get_key(), command2.get_key())
#
#
#     def test_update_directive(self):
#
#         logger.info(self._testMethodName)
#         recipe_string = JsonUtil.dumps(recipe_properties)
#
#         command1 = ControlPlaneManager.create_recipe(recipe_string=recipe_string)
#         uuid = command1.get_data('uuid')
#
#         command2 = ControlPlaneManager.decommission_recipe(uuid=uuid)
#         self.assertEqual(command1.get_key(), command2.get_key())
#
#         command3 = ControlPlaneManager.commission_recipe(uuid=uuid)
#         self.assertEqual(command1.get_key(), command3.get_key())
#
#         self.assertEqual(command1.get_data("recipe_directive"), 'commission')
#         self.assertEqual(command2.get_data("recipe_directive"), 'decommission')
#         self.assertEqual(command3.get_data("recipe_directive"), 'commission')
#
#
# # ------------------------------------------------------
# # ------------------------------------------------------
#
# @skip('skip / ControlPlaneLifecycleTests')
# class ControlPlaneLifecycleTests(TestCase):
#
#     # @skip('skip / test_recipe_lifecycle')
#     def test_recipe_lifecycle(self):
#         """
#         """
#
#         logger.info(self._testMethodName)
#         recipe_json_str = JsonUtil.dumps(recipe_properties)
#         command = ControlPlaneManager.create_recipe(recipe_string=recipe_json_str)
#         uuid = command.get_data('uuid')
#
#         ControlPlaneManager.commission_recipe(uuid=uuid)
#
#         logger.info(CmdUtil.to_json(command))
#         self.assertTrue(self.wait_for_deployment_processing())
#
#         ControlPlaneManager.decommission_recipe(uuid=uuid)
#
#         logger.info(CmdUtil.to_json(command))
#         self.assertTrue(self.wait_for_deployment_processing())
#
#
#     def wait_for_deployment_processing(self, max_passes = 10):
#         """
#         process until no more active journal entries are found, or we hit max pass limit.
#         """
#
#         logger.info(self._testMethodName)
#
#         passes = 0
#         while passes < max_passes:
#
#             passes += 1
#             entries = Deployment.get_active_entries()
#             if not entries:
#                 return True
#
#             for entry in entries:
#                 command = entry.get_cmd()
#                 ControlPlaneManager.process_active_journal(command=command)
#                 logger.info(f' deployment -----------------------------------------------')
#                 logger.info(f' kind / {command.get_kind()} / key {command.get_key()} / success / {command.is_success()}')
#                 logger.info(CmdUtil.to_json(command))
#
#             time.sleep(10)
#
#
#         return False
