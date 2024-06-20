import logging
import time
from unittest import skip

from django.test import TestCase

from api.control_plane.manager import ControlPlaneManager
from api.handlers.node_pool_handlers import NodePoolHandler
from api.sdk.k8s_client import *
from api.sdk.oci_dao import *
from journal.models import Journal
from utils import CmdUtil
from utils.utils_json import JsonUtil

logger = logging.getLogger("test")


# @skip('skip / NodePoolHandlerLifecycleTests')
class NodePoolHandlerLifecycleTests(TestCase):

    #  TODO - change to flat variables format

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

    @skip('skip / test_node_pool_lifecycle')
    def test_node_pool_lifecycle(self):
        """
        NOTE: this test will actually create a node pool, and then destroy it.
        """

        logger.info(self._testMethodName)

        recipe_json_str = JsonUtil.dumps(self.node_pool_test_recipe)

        comm_cmd = ControlPlaneManager.accept_recipe_directive(recipe=recipe_json_str, directive='commission')
        logger.info(CmdUtil.to_json(comm_cmd))
        self.assertTrue(self.wait_for_journal_processing())

        decom_cmd = ControlPlaneManager.accept_recipe_directive(recipe=recipe_json_str, directive='decommission')
        logger.info(CmdUtil.to_json(decom_cmd))
        self.assertTrue(self.wait_for_journal_processing())


    def wait_for_journal_processing(self, max_passes = 10):
        """
        process until no more active journal entries are found, or we hit max pass limit.
        """

        logger.info(self._testMethodName)

        passes = 0
        while passes < max_passes:

            passes += 1
            entries = Journal.get_active_entries()
            if not entries:
                return True

            for entry in entries:
                command = entry.get_cmd()
                ControlPlaneManager.process_active_journal(command=command)
                logger.info(f' process_active_journal -----------------------------------------------')
                logger.info(f' kind / {command.get_kind()} / key {command.get_key()} / success / {command.is_success()}')
                logger.info(CmdUtil.to_json(command))

            time.sleep(10)


        return False


# @skip('skip / NodePoolHandlerSelectionTests')
class NodePoolHandlerSelectionTests(TestCase):

    # @skip('skip / test_compatible_image_selection')
    def test_domain_selection(self):

        logger.info(self._testMethodName)
        for x in range(0,5):
            selection = NodePoolHandler.select_availability_domain()
            logger.info(selection)


    # @skip('skip / test_compatible_image_selection')
    def test_compatible_image_selection(self):
        logger.info(self._testMethodName)
        shape_names = [
            "BM.GPU.A10.4",
            "BM.GPU2.2",
            "BM.GPU3.8",
            "BM.GPU4.8",
            "BM.HPC2.36",
            "BM.Standard.A1.160",
            "VM.GPU.A10.1",
            "VM.GPU.A10.2",
            "VM.GPU2.1",
            "VM.GPU3.1",
            "VM.GPU3.2",
            "VM.GPU3.4",
            "VM.Optimized3.Flex",
            "VM.Standard.A1.Flex",
        ]

        logger.info(f'NOTE ... this test exercises a very expensive routine ... takes several seconds ... ')

        for name in shape_names:
            selection = NodePoolHandler.select_node_image(name)
            logger.info(f'{name} ------------------------\n {selection}')

