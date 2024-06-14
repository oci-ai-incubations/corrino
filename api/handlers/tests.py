import logging
import time
from unittest import skip

from django.test import TestCase

from api.control_plane.manager import ControlPlaneManager
from api.handlers.node_pool_handlers import NodePoolStep
from api.sdk.k8s_client import *
from api.sdk.oci_dao import *
from journal.models import Journal
from utils import CmdUtil
from utils.utils_json import JsonUtil

logger = logging.getLogger("test")


# @skip('skip / NodePoolHandlerTests')
class NodePoolHandlerTests(TestCase):

    node_pool_test_recipe = {
        "name": "LLama2 Test Recipe",
        "type": "inferencing",
        "node": {
            "node_shape": "VM.Standard.A1.Flex",
            # "node_shape": "VM.Standard3.Flex",
            "ocpu_count": "2",
            "node_memory_in_gbs": "20",
            "node_count": "1",
            "resources": {
                "nvidia.com/gpu": 2,
                "ephemeral-storage": "30Gi",
                "memory": "400Gi"
            }
        }
    }

    @skip('skip / test_node_pool_commission')
    def test_node_pool_commission(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.accept_recipe_directive(recipe=JsonUtil.dumps(self.node_pool_test_recipe), directive='commission')

        ControlPlaneManager.process_active_journal(command=command)
        logger.info(CmdUtil.to_json(command))

        while True:
            time.sleep(10)

            entries = Journal.get_active_entries()
            for entry in entries:
                command = entry.get_cmd()
                ControlPlaneManager.process_active_journal(command=command)
                logger.info(CmdUtil.to_json(command))
                if command.is_success():
                    break

        # self.assertTrue(command.is_success())

        # ControlPlaneManager.update_command_directive(command=command, directive='decommission')
        # ControlPlaneManager.process_active_journal(command=command)
        #
        # logger.debug(CmdUtil.to_json(command))
        # self.assertTrue(command.is_success())


    # @skip('skip / test_node_pool_decommission')
    # def test_node_pool_decommission(self):
    #
    #     logger.info(self._testMethodName)
    #
    #     command = Cmd(example_successful_command)
    #     command.add_data('success', None)
    #     command.add_data('recipe_directive', 'decommission')
    #     Journal.create_entry(command, command.get_data("uuid"))
    #     ControlPlaneManager.process_active_journal(command=command)
    #
    #     logger.info(CmdUtil.to_json(command))
    #     # self.assertTrue(command.is_success())
    #
    #     passes = 0
    #     while passes < 5:
    #         passes += 1
    #         time.sleep(10)
    #         ControlPlaneManager.process_active_journal(command=command)
    #         if command.is_success():
    #             break


    def test_domain_selection(self):

        logger.info(self._testMethodName)
        for x in range(0,5):
            selection = NodePoolStep.select_availability_domain()
            logger.info(selection)