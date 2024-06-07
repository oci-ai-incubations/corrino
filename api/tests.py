from django.test import TestCase

# Create your tests here.

import logging
from django.test import TestCase

from api.control_plane.cp_manager import ControlPlaneManager
from utils import Cmd, CmdUtil
from journal.models import Journal

logger = logging.getLogger("test")

simple_recipe = """
  {
    "type": "deployment",
    "recipe": {
      "type": "inferencing",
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

complex_recipe = """
[
  {
    "type": "deployment",
    "environment": [
      {
        "key": "RECIPE_BUCKET",
        "value": "corrino-recipes"
      },
      {
        "key": "IMAGE",
        "value": "iad.ocir.io/nmobsa/recipe/gpu_infer_vllm"
      },
      {
        "key": "CONTAINER_PORT",
        "value": "8084"
      },
      {
        "key": "INPUT_MOUNT",
        "value": "/models"
      },
      {
        "key": "INPUT_BUCKET",
        "value": "huggingface-models"
      },
      {
        "key": "MODEL_FILE",
        "value": "llama-2-7b-chat.Q4_K_M.gguf"
      },
      {
        "key": "OUTPUT_BUCKET",
        "value": "/huggingface-models-fine-tuned"
      },
      {
        "key": "OUTPUT_MOUNT",
        "value": "/outputs"
      },
      {
        "key": "MLFLOW_ENDPOINT",
        "value": "$CP_PASSES_MLFLOW_ENDPOINT"
      }
    ],
    "recipe": {
      "type": "inferencing",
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
      ],
      "command1": [
        "python3",
        "finetune_lora.py",
        "--mlflow-endpoint",
        "$MLFLOW_ENDPOINT"
      ],
      "command2": [
        "./server",
        "-m",
        "$INPUT_MOUNT/$MODEL_FILE",
        "-c",
        "512",
        "--host",
        "0.0.0.0",
        "--port",
        "$CONTAINER_PORT"
      ]
    },
    "volumes": [
      {
        "storage": "100Gi",
        "mount": "$INPUT_MOUNT",
        "source_bucket": "$INPUT_BUCKET",
        "source_object": "$MODEL_FILE"
      },
      {
        "storage": "1Ti",
        "mount": "$OUTPUT_MOUNT",
        "destination_bucket": "$OUTPUT_BUCKET"
      }
    ],
    "addons": [
      {
        "name": "gpu-operator",
        "version": "helm.sh/chart=gpu-operator-v24.3.0"
      },
      {
        "name": "mlflow",
        "version": "helm.sh/chart=mlflow-0.7.19"
      },
      {
        "name": "prometheus",
        "version": "helm.sh/chart=kube-prometheus-stack-58.7.2"
      },
      {
        "name": "grafana",
        "version": "helm.sh/chart=grafana-7.3.11"
      }
    ],
    "public": {
      "domain": "inference.carl-downs.com",
      "path": "/llama2"
    }
  },
  {
    "type": "load-balance",
    "domain": "carl-downs.com",
    "path": "/models/llama2/comparison",
    "deployments": [
      "deployment-12345",
      "deployment-67890"
    ]
  }
]

"""

class ControlPlaneTest(TestCase):
    """
    """

    def test_commission_recipe(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.handle_request(recipe=simple_recipe, directive='commission')
        print(CmdUtil.to_json(command))
        self.assertIsNotNone(command)

    def test_update_directive(self):

        logger.info(self._testMethodName)
        command1 = ControlPlaneManager.handle_request(recipe=simple_recipe, directive='commission')
        command2 = ControlPlaneManager.handle_request(recipe=simple_recipe, directive='decommission')
        self.assertEqual(command1.get_key(), command2.get_key())

        self.assertTrue(Journal.get_active_entries().count() > 0)
        ControlPlaneManager.process_active_journals()
        self.assertTrue(Journal.get_active_entries().count() == 0)

        updated_command = Journal.get_entry(command2.get_key())
        print(CmdUtil.to_json(updated_command))

    def test_active_journal_processing(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.handle_request(recipe=simple_recipe, directive='commission')

        self.assertTrue(Journal.get_active_entries().count() > 0)
        ControlPlaneManager.process_active_journals()
        self.assertTrue(Journal.get_active_entries().count() == 0)

        updated_command = Journal.get_entry(command.get_key())
        print(CmdUtil.to_json(updated_command))


    # def test_lease_management(self):
    #     logger.info(self._testMethodName)
    #
    #
    # def test_resumption(self):
    #     logger.info(self._testMethodName)
    #
    #
    # def test_recipe_revision(self):
    #     logger.info(self._testMethodName)


