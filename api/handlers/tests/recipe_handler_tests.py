import time
from unittest import skip

from django.test import TestCase

from api.control_plane.manifest import CorrinoCmd
from api.control_plane.manager import ControlPlaneManager
from api.control_plane.recipe import RecipeUtil
from api.handlers.recipe_handlers import RecipeDeploymentHandler, RecipeDecommissionHandler
from api.handlers.recipe_job_handlers import RecipeJobWaitForCompletionHandler, \
    RecipeJobReclamationHandler, RecipeJobDeployHandler
from journal.models import Journal
from utils import CmdUtil, Cmd
from utils.utils_json import JsonUtil
import logging

logger = logging.getLogger("test")

# ------------------------------------------------------
# ------------------------------------------------------

echo_recipe_properties = {

    "recipe_type": "inferencing",
    "recipe_name": "Test Recipe For Llama2B",
    "recipe_image_uri": 'hashicorp/http-echo',
    "recipe_replica_count": "1",
    "recipe_node_shape": "VM.Standard.A1.Flex",
    "recipe_node_architecture": "arm64",

    "recipe_resources_enabled": True,
    "recipe_gpu_count": None,
    "recipe_cpu_count": "1",
    "recipe_ephemeral_storage_size": "10gi",

    # "recipe_container_command": ["python","whatever.py"],
    "recipe_container_command_args": "-text=echo1",
    "recipe_container_port": "5678",
    "recipe_container_memory_size": "50Gi",

    "input_volume_name": None,
    "input_volume_size": "100Gi",
    "input_volume_mount": "/input/models",
    "input_volume_bucket": "model_bucket_in",
    "input_volume_object": None,

    "output_volume_name": None,
    "output_volume_size": "500Gi",
    "output_volume_mount": "/output/models",
    "output_volume_bucket": "model_bucket_out",

    "init_container_name": None,
    "init_container_command_args": None,

    "k8s_template_name": "echo_service_template.yaml"
}

# Ampere Inferencing Node Shape Requirements:
# This worked on nmobsa
# Shape configuration
# Shape: VM.Standard.A1.Flex
# OCPU count: 64
# Memory (GB): 360

ampere_inferencing_recipe_properties = {

    "recipe_type": "inferencing",
    "recipe_name": "Corrino Recipe Inference Ampere",
    "recipe_image_uri": 'ghcr.io/amperecomputingai/llama.cpp:1.2.0',
    "recipe_replica_count": "1",
    "recipe_node_shape": "VM.Standard.A1.Flex",
    "recipe_node_architecture": "arm64",

    "recipe_resources_enabled": False,
    "recipe_gpu_count": None,
    "recipe_cpu_count": "32",
    "recipe_ephemeral_storage_size": None,

    "recipe_container_command": ["/bin/sh","-c"],
    "recipe_container_command_args": ["pwd; ls -al; ./server -m /models/model.gguf -c 512 --host 0.0.0.0 --port 8084"],
    # "recipe_container_command_args": ["pwd; ls -al; ./server -m /input/models/llama-2-7b-chat.Q4_K_M.gguf -c 512 --host 0.0.0.0 --port 8084"],
    "recipe_container_port": "8084",
    "recipe_container_memory_size": "310Gi",

    # "input_volume_size": "500Gi",
    "input_volume_size": "100Gi",
    "input_volume_mount": "/models",
    # "input_volume_mount": "/input/models",
    "input_volume_bucket": "corrino-input-bucket",
    "input_volume_object": None,

    "output_volume_enabled": False,
    # "output_volume_size": "500Gi",
    # "output_volume_mount": "/output/models",
    # "output_volume_bucket": "corrino-output-bucket",

    "init_container_image_uri": "iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli",
    "init_container_command": ["/bin/sh","-c"],
    "init_container_args": ["oci os object get --bucket-name corrino-input-bucket --name llama-2-7b-chat.Q4_K_M.gguf --file /oracle/models/model.gguf"],
    # "init_container_args": ["oci os object bulk-download --bucket-name corrino-input-bucket --dest-dir /oracle/input/models/"],
    # "init_container_args": ["uname -a; pwd"],

    "k8s_template_name": "recipe_inferencing_service_template.yaml",
}

job_lifecycle_test_properties = {

    "recipe_type": "inferencing",
    "recipe_name": "Corrino Recipe Inference Ampere",
    "recipe_image_uri": 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli',
    "recipe_replica_count": "1",
    "recipe_node_shape": "VM.Standard.A1.Flex",
    "recipe_node_architecture": "arm64",

    "recipe_resources_enabled": False,
    "recipe_gpu_count": None,
    "recipe_cpu_count": "32",
    "recipe_ephemeral_storage_size": None,

    "recipe_container_command": ["/bin/sh","-c"],
    "recipe_container_command_args": ["pwd; ls -al; oci os ns get-metadata; env > /output/models/env.out; sleep 10"],
    "recipe_container_port": "8084",
    "recipe_container_memory_size": "10Gi",

    "input_volume_size": "50Gi",
    "input_volume_mount": "/input/models",
    "input_volume_bucket": "corrino-input-bucket",
    "input_volume_object": None,

    "output_volume_enabled": True,
    "output_volume_size": "50Gi",
    "output_volume_mount": "/output/models",
    "output_volume_bucket": "corrino-output-bucket",

    "init_container_image_uri": "iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli",
    "init_container_command": ["/bin/sh","-c"],
    "init_container_args": ["oci os object bulk-download --bucket-name corrino-input-bucket --dest-dir /oracle/input/models/"],
}


@skip('skip / DumpRecipeTests')
class DumpRecipeTests(TestCase):

    def test_recipe_output(self):
        """
        """
        logger.info(self._testMethodName)

        json_string = JsonUtil.dumps(echo_recipe_properties)
        logger.info(json_string)

        json_string = JsonUtil.dumps(ampere_inferencing_recipe_properties)
        logger.info(json_string)


# ------------------------------------------------------
# ------------------------------------------------------


@skip('skip / RecipeHandlerServiceLifecycleTests')
class RecipeHandlerServiceLifecycleTests(TestCase):

    @skip('skip / test_echo_service_lifecycle')
    def test_echo_service_lifecycle(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', echo_recipe_properties)

        is_success = RecipeDeploymentHandler.handle_step(cmd=cmd)

        logger.info(CmdUtil.to_json(cmd))
        self.assertTrue(is_success, 'handler returns True if successful')

        is_success = RecipeDecommissionHandler.handle_step(cmd=cmd)

        logger.info(CmdUtil.to_json(cmd))
        self.assertTrue(is_success, 'handler returns True if successful')


    def test_ampere_inferencing_service_lifecycle(self):
        """
        """
        logger.info(self._testMethodName)


        cmd = Cmd()
        cmd.add_data('recipe', ampere_inferencing_recipe_properties)

        # enable this to avoid interacting with the k8s cluster
        cmd.add_data('control_plane_dry_run', True)

        is_success = RecipeDeploymentHandler.handle_step(cmd=cmd)

        logger.info(CmdUtil.to_json(cmd))
        self.assertTrue(is_success, 'handler returns True if successful')

        # is_success = RecipeServiceDecommissionHandler.handle_step(cmd=cmd)
        #
        # logger.info(CmdUtil.to_json(cmd))
        # self.assertTrue(is_success, 'handler returns True if successful')




# ------------------------------------------------------
# ------------------------------------------------------


# @skip('skip / RecipeHandlerJobLifecycleTests')
class RecipeHandlerJobLifecycleTests(TestCase):


    # @skip('skip / RecipeYamlHelperTests')
    def test_recipe_job_handler(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = CorrinoCmd(context='inferencing')

        # TODO - derive canonical from recipe name
        cmd.set_canonical_name('recipe-job-test')
        cmd.set_recipe(job_lifecycle_test_properties)
        cmd.add_recipe_to_template_variables()

        cmd.set_manifest_type('job')
        cmd.set_manifest_name('finetuning')
        cmd.set_template_name('recipe_job_template.yaml')

        RecipeJobDeployHandler.handle_step(cmd=cmd)
        logger.info(CmdUtil.to_json(cmd))

        passes = 10

        while passes:
            logging.info(f'waiting for job to complete ... {passes}')
            time.sleep(15)
            completed = RecipeJobWaitForCompletionHandler.handle_step(cmd=cmd)
            if completed is True:
                break
            passes -= 1

        self.assertTrue(passes > 0)

        logger.info(CmdUtil.to_json(cmd))

        # with same command, change context and manifest

        cmd.set_context(context='cleanup')

        cmd.set_manifest_type('job')
        cmd.set_manifest_name('cleanup')
        cmd.set_template_name('cleanup_job_template.yaml')
        cmd.set_template_variable('cleanup_job_image_uri', 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli')
        cmd.set_template_variable('cleanup_job_node_selector_arch', 'arm64')
        RecipeJobReclamationHandler.handle_step(cmd=cmd)
        logger.info(CmdUtil.to_json(cmd))


# ------------------------------------------------------
# ------------------------------------------------------


# @skip('skip / RecipeYamlHelperTests')
# class RecipeYamlHelperTests(TestCase):
#
#
#     # @skip('skip / test_generate_inferencing_yaml')
#     def test_generate_inferencing_yaml(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = Cmd()
#         cmd.add_data('recipe', echo_recipe_properties)
#         yaml = RecipeUtil.generate_inferencing_service_yaml(cmd=cmd)
#         logger.info(yaml)
#
#
#     # @skip('skip / test_generate_output_pvc_yaml')
#     def test_generate_output_pvc_yaml(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = Cmd()
#         cmd.add_data('recipe', echo_recipe_properties)
#         yaml = RecipeUtil.generate_output_volume_pvc_yaml(cmd=cmd)
#         logger.info(yaml)
#
#
#     # @skip('skip / test_generate_finetuning_yaml')
#     def test_generate_finetuning_yaml(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = Cmd()
#         cmd.add_data('recipe', echo_recipe_properties)
#         yaml = RecipeUtil.generate_finetuning_job_yaml(cmd=cmd)
#         logger.info(yaml)
#
#
#     # @skip('skip / RecipeLifecycleTests')
#     def test_generate_cleanup_job_yaml(self):
#         """
#         """
#         logger.info(self._testMethodName)
#
#         cmd = Cmd()
#         cmd.add_data('recipe', echo_recipe_properties)
#         yaml = RecipeUtil.generate_finetuning_cleanup_job_yaml(cmd=cmd)
#         logger.info(yaml)
#
