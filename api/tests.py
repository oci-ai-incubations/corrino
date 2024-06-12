import logging
import time
from unittest import skip

from django.test import TestCase

from api.clients.oci_dao import OciWorkRequestDao, OciContainerEngineDao
from api.control_plane.cp_manager import ControlPlaneManager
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


@skip('skip / JournalLeaseTest')
class JournalLeaseTest(TestCase):

    def test_lease_management(self):
        logger.info(self._testMethodName)

    def test_lease_recovery_and_resumption(self):
        logger.info(self._testMethodName)


vm_standard_a1_flex_node_details = """
    {
        "baseline_ocpu_utilizations": null,
        "billing_type": "LIMITED_FREE",
        "gpu_description": null,
        "gpus": 0,
        "is_billed_for_stopped_instance": false,
        "is_flexible": true,
        "is_live_migration_supported": true,
        "is_subcore": false,
        "local_disk_description": null,
        "local_disks": 0,
        "local_disks_total_size_in_gbs": null,
        "max_vnic_attachment_options": {
            "default_per_ocpu": 1.0,
            "max": 24.0,
            "min": 2
        },
        "max_vnic_attachments": 2,
        "memory_in_gbs": 6.0,
        "memory_options": {
            "default_per_ocpu_in_g_bs": 6.0,
            "max_in_g_bs": 512.0,
            "max_per_numa_node_in_gbs": 512.0,
            "max_per_ocpu_in_gbs": 64.0,
            "min_in_g_bs": 1.0,
            "min_per_ocpu_in_gbs": 1.0
        },
        "min_total_baseline_ocpus_required": null,
        "network_ports": 1,
        "networking_bandwidth_in_gbps": 1.0,
        "networking_bandwidth_options": {
            "default_per_ocpu_in_gbps": 1.0,
            "max_in_gbps": 40.0,
            "min_in_gbps": 1.0
        },
        "ocpu_options": {
            "max": 80.0,
            "max_per_numa_node": 80.0,
            "min": 1.0
        },
        "ocpus": 1.0,
        "platform_config_options": null,
        "processor_description": "3.0 GHz Ampere® Altra™",
        "quota_names": [
            "standard-a1-memory-count",
            "standard-a1-memory-regional-count",
            "standard-a1-core-count",
            "standard-a1-core-regional-count"
        ],
        "rdma_bandwidth_in_gbps": 0,
        "rdma_ports": 0,
        "recommended_alternatives": null,
        "resize_compatible_shapes": [
            "VM.Standard.A1.Flex"
        ],
        "shape": "VM.Standard.A1.Flex"
    },
"""

node_pool_test_recipe = {
    "name": "LLama2 Test Recipe",
    "type": "inferencing",
    "node": {
      "node_shape": "VM.Standard3.Flex",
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


@skip('skip / ContainerEngineClientTest')
class ContainerEngineClientTest(TestCase):

    @skip('skip / test_ce_work_request_lists')
    def test_ce_work_request_lists(self):

        logger.info(self._testMethodName)
        response = OciContainerEngineDao.list_oke_work_requests()
        logger.info(response)

    @skip('skip / test_work_request_retrieval')
    def test_work_request_retrieval(self):

        logger.info(self._testMethodName)
        request_id = 'ocid1.clustersworkrequest.oc1.iad.aaaaaaaahnfbk7o6dk6jipvlmrbo7lahhxmqeu47em23ib7ilwa5bykoseqq'
        response = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=request_id)
        logger.info(response)


@skip('skip / WorkRequestClientTest')
class WorkRequestClientTest(TestCase):

    @skip('skip / test_work_request_retrieval')
    def test_work_request_lists(self):

        logger.info(self._testMethodName)
        response = OciWorkRequestDao.list_work_requests()
        logger.info(response)


working = {
  "kind": "inference",
  "key": 1,
  "data": {
    "recipe": {
      "name": "LLama2 Test Recipe",
      "type": "inferencing",
      "node": {
        "node_shape": "VM.Standard3.Flex",
        "ocpu_count": "2",
        "node_memory_in_gbs": "20",
        "node_count": "1",
        "resources": {
          "nvidia.com/gpu": 2,
          "ephemeral-storage": "30Gi",
          "memory": "400Gi"
        }
      }
    },
    "uuid": "439dcb35b3be18e29246c3b9c7f1d65c",
    "recipe_directive": "commission",
    "commission_steps": [
      "provision_node_resources",
      "provision_output_storage",
      "deploy_addons",
      "deploy_recipe_service",
      "deploy_public_access",
      "deploy_load_balancing"
    ],
    "decommission_steps": [
      "decommission_load_balancing",
      "decommission_public_access",
      "decommission_recipe_service",
      "decommission_object_storage",
      "decommission_node_resources",
      "decommission_addons"
    ],
    "compartment_id": "ocid1.compartment.oc1..aaaaaaaamta5llxe2uk2kzgq3qksbhkysgjtib34nvxmzl3m3gxr264dfj5q",
    "oke_cluster_id": "ocid1.cluster.oc1.iad.aaaaaaaadl6yomdel3z2jtpzlgvu67uwjiydha7ymg6nd52xecmfatbcu4sa",
    "region_name": "us-ashburn-1",
    "node_pool_create_request_id": "ocid1.clustersworkrequest.oc1.iad.aaaaaaaanrmqnic5hzahnu7375s3hbctlyfzaznfpregvbrt5wt3gzq3wq7a",
    "node_pool_id": "ocid1.nodepool.oc1.iad.aaaaaaaadjlffbtb3kkl42ousm5dsh2notdjrfyhwjx5ybfijnjhvzdvveea"
  },
  "log": [
    "2024-06-12 19:48:45.078798 provision_node_resources",
    "2024-06-12 19:48:51.233764 NodeStep / create_node_pool",
    "2024-06-12 19:49:09.885457 NodeStep / node pool id / ocid1.nodepool.oc1.iad.aaaaaaaadjlffbtb3kkl42ousm5dsh2notdjrfyhwjx5ybfijnjhvzdvveea",
    "2024-06-12 19:49:48.989584 NodeStep / node pool provisioning state / IN_PROGRESS"
  ]
}

# @skip('skip / NodeHandlerTest')
class NodeHandlerTest(TestCase):
    """
    """

    # @skip('skip / test_node_pool_commission')
    def test_node_pool_commission(self):

        logger.info(self._testMethodName)
        command = ControlPlaneManager.accept_recipe_directive(recipe=JsonUtil.dumps(node_pool_test_recipe), directive='commission')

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

        # ControlPlaneManager.update_recipe_directive(command=command, directive='decommission')
        # ControlPlaneManager.process_active_journal(command=command)
        #
        # logger.debug(CmdUtil.to_json(command))
        # self.assertTrue(command.is_success())


    @skip('skip / test_node_pool_decommission')
    def test_node_pool_decommission(self):

        logger.info(self._testMethodName)

        node_pool_test_recipe['node_pool_id'] ='ocid1.nodepool.oc1.iad.aaaaaaaa573cvkytycwtfkr2esqdxib6tcaviad2ym4rat22jnpxxdmbayda'
        command = ControlPlaneManager.accept_recipe_directive(recipe=JsonUtil.dumps(node_pool_test_recipe), directive='decommission')
        ControlPlaneManager.process_active_journal(command=command)

        logger.info(CmdUtil.to_json(command))
        # self.assertTrue(command.is_success())


complex_recipe = """
[
  {
    "name": "LLama2 Test Recipe",
    "type": "inferencing",
    "storage": {
      "source_bucket": "$RECIPE_BUCKET",
      "source_object": null
    },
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

