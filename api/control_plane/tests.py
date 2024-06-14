import logging
import time
from unittest import skip

from django.test import TestCase

from api.sdk.oci_dao import OciWorkRequestDao, OciContainerEngineDao
from api.control_plane.manager import ControlPlaneManager
from utils import Cmd, CmdUtil
from journal.models import Journal
from utils.utils_json import JsonUtil

logger = logging.getLogger("test")

simple_recipe = """
  {
    "name": "LLama2 Test Recipe",
    "type": "inferencing",
    "storage": {
      "source_bucket": "$RECIPE_BUCKET",
      "source_object": null
    },
    "node": {
      "oci_shape": "BM.GPU.A10",
      "resources": {
        "nvidia.com/gpu": 2,
        "ephemeral-storage": "30Gi",
        "memory": "400Gi"
      }
    },
    "container": {
      "image": "IMAGE",
      "targetPort": "$CONTAINER_PORT",
      "command": [
        "/bin/sh",
        "-c"
      ],
      "args": [
        "./server -m $INPUT_MOUNT/$MODEL_FILE -c 512 --host 0.0.0.0 --port $CONTAINER_PORT"
      ]
    },
    "volumes": [
      {
        "storage": "100Gi",
        "mount": "$INPUT_MOUNT",
        "source_bucket": "$INPUT_BUCKET",
        "source_object": "$MODEL_FILE"
      }
    ]
  }
"""

@skip('skip / ControlPlaneTest')
class ControlPlaneTest(TestCase):
    """
    """

    def test_commission_recipe(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.accept_recipe_directive(recipe=simple_recipe, directive='commission')
        logger.debug(CmdUtil.to_json(command))
        self.assertIsNotNone(command)

    def test_update_directive(self):

        logger.info(self._testMethodName)
        command1 = ControlPlaneManager.accept_recipe_directive(recipe=simple_recipe, directive='commission')
        command2 = ControlPlaneManager.accept_recipe_directive(recipe=simple_recipe, directive='decommission')
        self.assertEqual(command1.get_key(), command2.get_key())

        self.assertTrue(Journal.get_active_entries().count() > 0)
        ControlPlaneManager.process_active_journals()
        self.assertTrue(Journal.get_active_entries().count() == 0)

        updated_command = Journal.get_entry(command2.get_key())
        logger.debug(CmdUtil.to_json(updated_command))

    def test_active_journal_processing(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.accept_recipe_directive(recipe=simple_recipe, directive='commission')

        self.assertTrue(Journal.get_active_entries().count() > 0)
        ControlPlaneManager.process_active_journals()
        self.assertTrue(Journal.get_active_entries().count() == 0)

        updated_command = Journal.get_entry(command.get_key())
        logger.debug(CmdUtil.to_json(updated_command))


@skip('skip / ControlPlaneJournalLeaseTest')
class ControlPlaneJournalLeaseTest(TestCase):

    def test_lease_management(self):
        logger.info(self._testMethodName)

    def test_lease_recovery_and_resumption(self):
        logger.info(self._testMethodName)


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
