import time
from unittest import skip

from django.test import TestCase

from api.control_plane.manager import ControlPlaneManager
from api.control_plane.recipe import RecipeYamlHelper
from api.handlers.recipe_handlers import RecipeFinetuningJobHandler, RecipeInferencingServiceHandler, \
    RecipeDecommissionHandler
from journal.models import Journal
from utils import CmdUtil, Cmd
from utils.utils_json import JsonUtil
import logging

logger = logging.getLogger("test")

# ------------------------------------------------------
# ------------------------------------------------------

recipe_properties = {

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

    "k8s_template_name": "echo_service_template.yaml",
}


# ------------------------------------------------------
# ------------------------------------------------------


# @skip('skip / RecipeHandlerServiceLifecycleTests')
class RecipeHandlerServiceLifecycleTests(TestCase):

    def test_recipe_service_lifecycle(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        is_success = RecipeInferencingServiceHandler.handle_step(cmd=cmd)
        logger.info(CmdUtil.to_json(cmd))
        self.assertTrue(is_success, 'handler returns True if successful')

        recipe = cmd.get_data('recipe')

        is_success = RecipeDecommissionHandler.handle_step(cmd=cmd)
        logger.info(CmdUtil.to_json(cmd))
        self.assertTrue(is_success, 'handler returns True if successful')




# ------------------------------------------------------
# ------------------------------------------------------


@skip('skip / RecipeHandlerJobLifecycleTests')
class RecipeHandlerJobLifecycleTests(TestCase):


    @skip('skip / RecipeYamlHelperTests')
    def test_recipe_job_handler(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        RecipeFinetuningJobHandler.handle_step(cmd=cmd)
        logger.info(CmdUtil.to_json(cmd))



# ------------------------------------------------------
# ------------------------------------------------------


@skip('skip / RecipeYamlHelperTests')
class RecipeYamlHelperTests(TestCase):

    # "recipe_weights_file": "llama-2-7b-chat.Q4_K_M.gguf",
    # command for initContainer:
    #         "oci os object get --bucket-name $input_volume_bucket
    #         --name $recipe_weights_file --file /oracle/$input_volume_mount/$recipe_weights_file"


    # @skip('skip / test_generate_inferencing_yaml')
    def test_generate_inferencing_yaml(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        yaml = RecipeYamlHelper.generate_inferencing_service_yaml(cmd=cmd)
        logger.info(yaml)


    # @skip('skip / test_generate_output_pvc_yaml')
    def test_generate_output_pvc_yaml(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        yaml = RecipeYamlHelper.generate_output_volume_pvc_yaml(cmd=cmd)
        logger.info(yaml)


    # @skip('skip / test_generate_finetuning_yaml')
    def test_generate_finetuning_yaml(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        yaml = RecipeYamlHelper.generate_finetuning_job_yaml(cmd=cmd)
        logger.info(yaml)


    # @skip('skip / RecipeLifecycleTests')
    def test_generate_cleanup_job_yaml(self):
        """
        """
        logger.info(self._testMethodName)

        cmd = Cmd()
        cmd.add_data('recipe', recipe_properties)
        yaml = RecipeYamlHelper.generate_finetuning_cleanup_job_yaml(cmd=cmd)
        logger.info(yaml)

