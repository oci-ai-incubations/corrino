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

