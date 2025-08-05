import logging
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone

from api.control_plane.digest import Digest
from api.models.models import (
    # Lookup Models
    Precision, CheckpointFormat, GPUArch, LLMFamily, InterconnectType, DeploymentStrategy,
    # Main Models
    Deployment, Manifest, LLMModel, InferenceEngine, GPUShape, DeploymentOption
)

logger = logging.getLogger("test")


# =============================================================================
# Lookup Model Tests
# =============================================================================

class PrecisionModelTest(TestCase):
    """Test cases for Precision model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.precision_fp16 = Precision.objects.create(
            code="fp16",
            bytes_per_parameter=2
        )
        cls.precision_fp32 = Precision.objects.create(
            code="fp32", 
            bytes_per_parameter=4
        )
    
    def test_precision_creation(self):
        """Test basic precision creation"""
        precision = Precision.objects.create(code="int8", bytes_per_parameter=1)
        self.assertEqual(precision.code, "int8")
        self.assertEqual(precision.bytes_per_parameter, 1)
    
    def test_precision_str_representation(self):
        """Test string representation of precision"""
        self.assertEqual(str(self.precision_fp16), "fp16")
        self.assertEqual(str(self.precision_fp32), "fp32")
    
    def test_precision_unique_code_constraint(self):
        """Test that precision codes must be unique"""
        with self.assertRaises(IntegrityError):
            Precision.objects.create(code="fp16", bytes_per_parameter=2)
    
    def test_precision_code_max_length(self):
        """Test precision code max length constraint"""
        # Should work with 8 characters
        precision = Precision(code="12345678", bytes_per_parameter=1)
        precision.full_clean()  # This should not raise an error
        
        # Should fail with more than 8 characters
        precision_long = Precision(code="123456789", bytes_per_parameter=1)
        with self.assertRaises(ValidationError):
            precision_long.full_clean()


class CheckpointFormatModelTest(TestCase):
    """Test cases for CheckpointFormat model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.format_safetensors = CheckpointFormat.objects.create(code="safetensors")
        cls.format_gguf = CheckpointFormat.objects.create(code="gguf")
    
    def test_checkpoint_format_creation(self):
        """Test basic checkpoint format creation"""
        format_obj = CheckpointFormat.objects.create(code="trt_plan")
        self.assertEqual(format_obj.code, "trt_plan")
    
    def test_checkpoint_format_str_representation(self):
        """Test string representation of checkpoint format"""
        self.assertEqual(str(self.format_safetensors), "safetensors")
        self.assertEqual(str(self.format_gguf), "gguf")
    
    def test_checkpoint_format_unique_code_constraint(self):
        """Test that checkpoint format codes must be unique"""
        with self.assertRaises(IntegrityError):
            CheckpointFormat.objects.create(code="safetensors")
    
    def test_checkpoint_format_code_max_length(self):
        """Test checkpoint format code max length constraint"""
        # Should work with 16 characters
        format_obj = CheckpointFormat(code="1234567890123456")
        format_obj.full_clean()  # This should not raise an error
        
        # Should fail with more than 16 characters
        format_long = CheckpointFormat(code="12345678901234567")
        with self.assertRaises(ValidationError):
            format_long.full_clean()


class GPUArchModelTest(TestCase):
    """Test cases for GPUArch model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.arch_sm80 = GPUArch.objects.create(code="SM80", vendor="NVIDIA")
        cls.arch_mi300x = GPUArch.objects.create(code="MI300X", vendor="AMD")
    
    def test_gpu_arch_creation(self):
        """Test basic GPU architecture creation"""
        arch = GPUArch.objects.create(code="SM90", vendor="NVIDIA")
        self.assertEqual(arch.code, "SM90")
        self.assertEqual(arch.vendor, "NVIDIA")
    
    def test_gpu_arch_str_representation(self):
        """Test string representation of GPU architecture"""
        self.assertEqual(str(self.arch_sm80), "SM80 (NVIDIA)")
        self.assertEqual(str(self.arch_mi300x), "MI300X (AMD)")
    
    def test_gpu_arch_unique_code_constraint(self):
        """Test that GPU architecture codes must be unique"""
        with self.assertRaises(IntegrityError):
            GPUArch.objects.create(code="SM80", vendor="Intel")
    
    def test_gpu_arch_code_max_length(self):
        """Test GPU architecture code max length constraint"""
        # Should work with 16 characters
        arch = GPUArch(code="1234567890123456", vendor="Intel")
        arch.full_clean()
        
        # Should fail with more than 16 characters
        arch_long = GPUArch(code="12345678901234567", vendor="Intel")
        with self.assertRaises(ValidationError):
            arch_long.full_clean()


class LLMFamilyModelTest(TestCase):
    """Test cases for LLMFamily model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.family_llama = LLMFamily.objects.create(name="llama")
        cls.family_mistral = LLMFamily.objects.create(name="mistral")
    
    def test_llm_family_creation(self):
        """Test basic LLM family creation"""
        family = LLMFamily.objects.create(name="falcon")
        self.assertEqual(family.name, "falcon")
    
    def test_llm_family_str_representation(self):
        """Test string representation of LLM family"""
        self.assertEqual(str(self.family_llama), "llama")
        self.assertEqual(str(self.family_mistral), "mistral")
    
    def test_llm_family_unique_name_constraint(self):
        """Test that LLM family names must be unique"""
        with self.assertRaises(IntegrityError):
            LLMFamily.objects.create(name="llama")
    
    def test_llm_family_name_max_length(self):
        """Test LLM family name max length constraint"""
        # Should work with 32 characters
        family = LLMFamily(name="12345678901234567890123456789012")
        family.full_clean()
        
        # Should fail with more than 32 characters
        family_long = LLMFamily(name="123456789012345678901234567890123")
        with self.assertRaises(ValidationError):
            family_long.full_clean()


class InterconnectTypeModelTest(TestCase):
    """Test cases for InterconnectType model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.interconnect_nvlink = InterconnectType.objects.create(
            code="nvlink", 
            bandwidth_gbps=600
        )
        cls.interconnect_pcie = InterconnectType.objects.create(
            code="pcie", 
            bandwidth_gbps=64
        )
    
    def test_interconnect_type_creation(self):
        """Test basic interconnect type creation"""
        interconnect = InterconnectType.objects.create(
            code="infinity_fabric", 
            bandwidth_gbps=800
        )
        self.assertEqual(interconnect.code, "infinity_fabric")
        self.assertEqual(interconnect.bandwidth_gbps, 800)
    
    def test_interconnect_type_creation_without_bandwidth(self):
        """Test interconnect type creation without bandwidth (optional field)"""
        interconnect = InterconnectType.objects.create(code="none")
        self.assertEqual(interconnect.code, "none")
        self.assertIsNone(interconnect.bandwidth_gbps)
    
    def test_interconnect_type_str_representation(self):
        """Test string representation of interconnect type"""
        self.assertEqual(str(self.interconnect_nvlink), "nvlink")
        self.assertEqual(str(self.interconnect_pcie), "pcie")
    
    def test_interconnect_type_unique_code_constraint(self):
        """Test that interconnect type codes must be unique"""
        with self.assertRaises(IntegrityError):
            InterconnectType.objects.create(code="nvlink", bandwidth_gbps=700)


class DeploymentStrategyModelTest(TestCase):
    """Test cases for DeploymentStrategy model"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.strategy_single_gpu = DeploymentStrategy.objects.create(
            code="single_gpu",
            description="Single GPU deployment for small models"
        )
        cls.strategy_tensor_parallel = DeploymentStrategy.objects.create(
            code="tensor_parallel",
            description="Tensor parallelism across multiple GPUs"
        )
    
    def test_deployment_strategy_creation(self):
        """Test basic deployment strategy creation"""
        strategy = DeploymentStrategy.objects.create(
            code="pipeline_parallel",
            description="Pipeline parallelism for large models"
        )
        self.assertEqual(strategy.code, "pipeline_parallel")
        self.assertEqual(strategy.description, "Pipeline parallelism for large models")
    
    def test_deployment_strategy_creation_without_description(self):
        """Test deployment strategy creation without description (optional field)"""
        strategy = DeploymentStrategy.objects.create(code="hybrid")
        self.assertEqual(strategy.code, "hybrid")
        self.assertEqual(strategy.description, "")
    
    def test_deployment_strategy_str_representation(self):
        """Test string representation of deployment strategy"""
        self.assertEqual(str(self.strategy_single_gpu), "single_gpu")
        self.assertEqual(str(self.strategy_tensor_parallel), "tensor_parallel")
    
    def test_deployment_strategy_unique_code_constraint(self):
        """Test that deployment strategy codes must be unique"""
        with self.assertRaises(IntegrityError):
            DeploymentStrategy.objects.create(code="single_gpu")


# =============================================================================
# Main Model Tests
# =============================================================================

class DeploymentModelTest(TestCase):
    """
    Test cases for Deployment model
    See https://docs.djangoproject.com/en/4.1/topics/db/queries/#querying-jsonfield
    """

    def test_deployment_filter_queries(self):
        """Test deployment filtering with JSONField queries"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.add_data('a', True)
        cmd.add_data('b', {'whatever': 30, "what": False})
        cmd.add_data('c', 'ok')
        cmd.add_data('user_id', 5000)
        cmd.add_data('owner', 'Bob')
        Deployment.create_entry(cmd, '8w0e9r8w9er8we')

        cmd.add_data('a', False)
        cmd.add_data('b', {'whatever': 30000, "goober": True})
        cmd.add_data('c', 'not ok')
        cmd.add_data('d', 1)
        cmd.add_data('user_id', 5001)
        cmd.add_data('owner', 'Bob')
        Deployment.create_entry(cmd, 'owerioweiroweir')

        # (2 matches)
        results = Deployment.objects.all()
        self.assertTrue(len(results) == 2)
        for worker in results:
            cmd = worker.get_cmd()
            self.assertIsInstance(cmd, Digest)

        # Boolean value
        results = Deployment.objects.filter(command__data__a=True)
        self.assertTrue(len(results) == 1)

        # nested
        results = Deployment.objects.filter(command__data__b__whatever=30)
        self.assertTrue(len(results) == 1)

        # String value
        results = Deployment.objects.filter(command__data__c='ok')
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present and has value
        results = Deployment.objects.filter(command__data__d=1)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present
        results = Deployment.objects.filter(command__data__d__isnull=False)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute not present
        results = Deployment.objects.filter(command__data__d__isnull=True)
        self.assertTrue(len(results) == 1)

        # specific integer
        results = Deployment.objects.filter(command__data__user_id=5000)
        self.assertTrue(len(results) == 1)

        # match multiple (2 matches)
        results = Deployment.objects.filter(command__data__owner='Bob')
        self.assertTrue(len(results) == 2)

        # specific dict
        results = Deployment.objects.filter(command__data__b={'whatever': 30000, "goober": True})
        self.assertTrue(len(results) == 1)

        # variables
        whatever_value = 30000
        goober_value = True
        results = Deployment.objects.filter(command__data__b={'whatever': whatever_value, "goober": goober_value})
        self.assertTrue(len(results) == 1)

        # top dict contains (2 matches)
        results = Deployment.objects.filter(command__data__contains={'owner': 'Bob'})
        self.assertTrue(len(results) == 2)

        # nested dict contains
        results = Deployment.objects.filter(command__data__b__contains={'goober': True})
        self.assertTrue(len(results) == 1)

        # nested dict contains multiple key/value pairs
        results = Deployment.objects.filter(command__data__b__contains={'goober': True, 'whatever': 30000})
        self.assertTrue(len(results) == 1)

        # ignore case anywhere
        results = Deployment.objects.filter(command__data__icontains='GOOBER')
        self.assertTrue(len(results) == 1)

        # has keys (2 matches)
        results = Deployment.objects.filter(command__data__has_keys=['owner','user_id'])
        self.assertTrue(len(results) == 2)

        # has any keys
        results = Deployment.objects.filter(command__data__has_any_keys=['nope','d'])
        self.assertTrue(len(results) == 1)

    def test_get_entry_by_uuid(self):
        """Test retrieving deployments by UUID"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create test deployments with specific UUIDs
        test_uuid1 = 'test-uuid-12345'
        test_uuid2 = 'test-uuid-67890'
        non_existent_uuid = 'non-existent-uuid'
        
        # Create first deployment
        cmd1 = Digest()
        cmd1.add_data('name', 'Test Deployment 1')
        cmd1.add_data('version', 1)
        Deployment.create_entry(cmd1, test_uuid1)
        
        # Create second deployment
        cmd2 = Digest()
        cmd2.add_data('name', 'Test Deployment 2')
        cmd2.add_data('version', 2)
        Deployment.create_entry(cmd2, test_uuid2)
        
        # Test retrieving by valid UUID
        deployment1 = Deployment.get_entry_by_uuid(test_uuid1)
        self.assertIsNotNone(deployment1)
        self.assertEqual(deployment1.uuid, test_uuid1)
        
        # Verify the data in the retrieved deployment
        cmd_data = deployment1.get_cmd()
        self.assertEqual(cmd_data.get_data('name'), 'Test Deployment 1')
        self.assertEqual(cmd_data.get_data('version'), 1)
        
        # Test retrieving by second valid UUID
        deployment2 = Deployment.get_entry_by_uuid(test_uuid2)
        self.assertIsNotNone(deployment2)
        self.assertEqual(deployment2.uuid, test_uuid2)
        
        # Test retrieving by non-existent UUID should return None
        deployment_none = Deployment.get_entry_by_uuid(non_existent_uuid)
        self.assertIsNone(deployment_none)

    def test_deployment_states(self):
        """Test deployment state management"""
        cmd = Digest()
        cmd.add_data('test', 'state management')
        deployment_id = Deployment.create_entry(cmd, 'test-uuid-states')
        
        # Test initial state
        entry = Deployment.get_entry(deployment_id)
        self.assertEqual(entry.state, Deployment.States.ACTIVE)
        
        # Test state transitions
        Deployment.update_cmd_deploying(cmd)
        entry = Deployment.get_entry(deployment_id)
        self.assertEqual(entry.state, Deployment.States.DEPLOYING)
        
        Deployment.update_cmd_monitoring(cmd)
        entry = Deployment.get_entry(deployment_id)
        self.assertEqual(entry.state, Deployment.States.MONITORING)
        
        # Test is_ready_for_dependents
        self.assertTrue(entry.is_ready_for_dependents())
        
        # Test should_trigger_dependency_activation
        self.assertTrue(Deployment.should_trigger_dependency_activation(Deployment.States.MONITORING))
        self.assertFalse(Deployment.should_trigger_dependency_activation(Deployment.States.ACTIVE))

    def test_deployment_state_queries(self):
        """Test deployment state-based queries"""
        # Create deployments in different states
        cmd1 = Digest()
        cmd1.add_data('test', 'active')
        id1 = Deployment.create_entry(cmd1, 'uuid-active')
        
        cmd2 = Digest()
        cmd2.add_data('test', 'failed')
        id2 = Deployment.create_entry(cmd2, 'uuid-failed')
        Deployment.update_cmd_failed(cmd2)
        
        cmd3 = Digest()
        cmd3.add_data('test', 'monitoring')
        id3 = Deployment.create_entry(cmd3, 'uuid-monitoring')
        Deployment.update_cmd_monitoring(cmd3)
        
        # Test various state queries
        active_entries = Deployment.get_active_entries()
        self.assertEqual(len(active_entries), 1)
        self.assertEqual(active_entries[0].id, id1)
        
        failed_entries = Deployment.get_failed_entries()
        self.assertEqual(len(failed_entries), 1)
        self.assertEqual(failed_entries[0].id, id2)
        
        monitoring_entries = Deployment.get_monitoring_entries()
        self.assertEqual(len(monitoring_entries), 1)
        self.assertEqual(monitoring_entries[0].id, id3)
        
        # Test current entries (excludes archived and canceled)
        current_entries = Deployment.get_all_current_entries()
        self.assertEqual(len(current_entries), 3)


class ManifestModelTest(TestCase):
    """Test cases for Manifest model"""
    
    def test_manifest_creation(self):
        """Test basic manifest creation"""
        yaml_content = """
apiVersion: v1
kind: Pod
metadata:
  name: test-pod
"""
        manifest = Manifest.objects.create(
            uuid="test-manifest-uuid",
            yaml=yaml_content
        )
        self.assertEqual(manifest.uuid, "test-manifest-uuid")
        self.assertIn("test-pod", manifest.yaml)
    
    def test_manifest_str_representation(self):
        """Test string representation of manifest"""
        manifest = Manifest.objects.create(
            uuid="test-uuid-123", 
            yaml="test: yaml"
        )
        expected_str = f'Manifest {manifest.id} / test-uuid-123'
        self.assertEqual(str(manifest), expected_str)
    
    def test_manifest_ordering(self):
        """Test manifest ordering by created_at descending"""
        # Create manifests in sequence
        manifest1 = Manifest.objects.create(uuid="first", yaml="yaml1")
        manifest2 = Manifest.objects.create(uuid="second", yaml="yaml2")
        manifest3 = Manifest.objects.create(uuid="third", yaml="yaml3")
        
        # Get all manifests - should be in reverse order of creation
        manifests = list(Manifest.objects.all())
        self.assertEqual(manifests[0].uuid, "third")
        self.assertEqual(manifests[1].uuid, "second")
        self.assertEqual(manifests[2].uuid, "first")


class LLMModelTest(TestCase):
    """Test cases for LLMModel"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.llama_family = LLMFamily.objects.create(name="llama")
        cls.mistral_family = LLMFamily.objects.create(name="mistral")
        cls.fp16_precision = Precision.objects.create(code="fp16", bytes_per_parameter=2)
        cls.fp32_precision = Precision.objects.create(code="fp32", bytes_per_parameter=4)
    
    def test_llm_model_creation(self):
        """Test basic LLM model creation"""
        model = LLMModel.objects.create(
            name="llama-2-7b",
            family=self.llama_family,
            num_param_in_billions=7.0,
            num_hidden_layers=32,
            num_attention_heads=32,
            num_key_value_heads=32,
            intermediate_size=11008,
            hidden_size=4096,
            head_dim=128,
            precision=self.fp16_precision
        )
        self.assertEqual(model.name, "llama-2-7b")
        self.assertEqual(model.family, self.llama_family)
        self.assertEqual(model.num_param_in_billions, 7.0)
        self.assertEqual(model.precision, self.fp16_precision)
    
    def test_llm_model_str_representation(self):
        """Test string representation of LLM model"""
        model = LLMModel.objects.create(
            name="llama-2-13b",
            family=self.llama_family,
            num_param_in_billions=13.0,
            num_hidden_layers=40,
            num_attention_heads=40,
            num_key_value_heads=40,
            intermediate_size=13824,
            hidden_size=5120,
            head_dim=128,
            precision=self.fp16_precision
        )
        self.assertEqual(str(model), "llama-2-13b (13.0B)")
    
    def test_llm_model_unique_name_constraint(self):
        """Test that LLM model names must be unique"""
        LLMModel.objects.create(
            name="unique-model",
            family=self.llama_family,
            num_param_in_billions=7.0,
            num_hidden_layers=32,
            num_attention_heads=32,
            num_key_value_heads=32,
            intermediate_size=11008,
            hidden_size=4096,
            head_dim=128,
            precision=self.fp16_precision
        )
        
        with self.assertRaises(IntegrityError):
            LLMModel.objects.create(
                name="unique-model",  # Duplicate name
                family=self.mistral_family,
                num_param_in_billions=7.0,
                num_hidden_layers=32,
                num_attention_heads=32,
                num_key_value_heads=32,
                intermediate_size=11008,
                hidden_size=4096,
                head_dim=128,
                precision=self.fp32_precision
            )
    
    def test_llm_model_foreign_key_constraints(self):
        """Test that foreign key constraints work properly"""
        model = LLMModel.objects.create(
            name="test-fk-model",
            family=self.llama_family,
            num_param_in_billions=7.0,
            num_hidden_layers=32,
            num_attention_heads=32,
            num_key_value_heads=32,
            intermediate_size=11008,
            hidden_size=4096,
            head_dim=128,
            precision=self.fp16_precision
        )
        
        # Test that the relationships work
        self.assertEqual(model.family.name, "llama")
        self.assertEqual(model.precision.code, "fp16")
        
        # Test CASCADE/PROTECT behavior would be tested in integration tests


class InferenceEngineTest(TestCase):
    """Test cases for InferenceEngine"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        # Create related objects
        cls.llama_family = LLMFamily.objects.create(name="llama")
        cls.mistral_family = LLMFamily.objects.create(name="mistral")
        
        cls.fp16_precision = Precision.objects.create(code="fp16", bytes_per_parameter=2)
        cls.int8_precision = Precision.objects.create(code="int8", bytes_per_parameter=1)
        
        cls.safetensors_format = CheckpointFormat.objects.create(code="safetensors")
        cls.gguf_format = CheckpointFormat.objects.create(code="gguf")
        
        cls.sm80_arch = GPUArch.objects.create(code="SM80", vendor="NVIDIA")
        cls.sm90_arch = GPUArch.objects.create(code="SM90", vendor="NVIDIA")
    
    def test_inference_engine_creation(self):
        """Test basic inference engine creation"""
        engine = InferenceEngine.objects.create(
            name="vLLM",
            version="0.2.5",
            tp_support=True,
            pp_support=True,
            multinode_tp_support=False,
            needs_nvlink_for_tp=True,
            needs_rdma_for_xnode=False,
            container_image="vllm/vllm-openai:latest",
            docs_url="https://docs.vllm.ai"
        )
        
        # Add many-to-many relationships
        engine.supported_families.add(self.llama_family, self.mistral_family)
        engine.supported_precisions.add(self.fp16_precision, self.int8_precision)
        engine.supported_chk_formats.add(self.safetensors_format)
        engine.supported_gpu_arches.add(self.sm80_arch, self.sm90_arch)
        
        self.assertEqual(engine.name, "vLLM")
        self.assertEqual(engine.version, "0.2.5")
        self.assertTrue(engine.tp_support)
        self.assertTrue(engine.needs_nvlink_for_tp)
        self.assertEqual(engine.supported_families.count(), 2)
        self.assertEqual(engine.supported_precisions.count(), 2)
    
    def test_inference_engine_str_representation(self):
        """Test string representation of inference engine"""
        engine = InferenceEngine.objects.create(
            name="TensorRT-LLM",
            version="0.7.1",
            container_image="nvidia/trt-llm:latest",
            docs_url="https://nvidia.github.io/TensorRT-LLM"
        )
        self.assertEqual(str(engine), "TensorRT-LLM v0.7.1")
    
    def test_inference_engine_many_to_many_relationships(self):
        """Test many-to-many relationships work correctly"""
        engine = InferenceEngine.objects.create(
            name="TGI",
            version="1.4.0",
            container_image="ghcr.io/huggingface/text-generation-inference:latest",
            docs_url="https://huggingface.co/docs/text-generation-inference"
        )
        
        # Test adding and querying relationships
        engine.supported_families.add(self.llama_family)
        engine.supported_precisions.add(self.fp16_precision)
        engine.supported_chk_formats.add(self.safetensors_format, self.gguf_format)
        engine.supported_gpu_arches.add(self.sm80_arch)
        
        self.assertIn(self.llama_family, engine.supported_families.all())
        self.assertIn(self.fp16_precision, engine.supported_precisions.all())
        self.assertEqual(engine.supported_chk_formats.count(), 2)
        
        # Test reverse relationships
        self.assertIn(engine, self.llama_family.inferenceengine_set.all())


class GPUShapeTest(TestCase):
    """Test cases for GPUShape"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        cls.sm80_arch = GPUArch.objects.create(code="SM80", vendor="NVIDIA")
        cls.sm90_arch = GPUArch.objects.create(code="SM90", vendor="NVIDIA")
        
        cls.nvlink_interconnect = InterconnectType.objects.create(
            code="nvlink", 
            bandwidth_gbps=600
        )
        cls.pcie_interconnect = InterconnectType.objects.create(
            code="pcie", 
            bandwidth_gbps=64
        )
    
    def test_gpu_shape_creation(self):
        """Test basic GPU shape creation"""
        shape = GPUShape.objects.create(
            name="BM.GPU.A100.8",
            gpu_arch=self.sm80_arch,
            gpu_vram_gb=80,
            gpus_per_node=8,
            cpu_memory_gb=1024,
            interconnect_type=self.nvlink_interconnect,
            rdma_bandwidth_gbps=200,
            estimated_cost_per_hour=24.50,
            has_nvlink=True,
            supports_mig=True,
            per_gpu_memory_bandwidth_gbps=1935,
            per_gpu_compute_tflops_bf16=312.0,
            region="us-ashburn-1",
            local_nvme_gb=6400
        )
        
        self.assertEqual(shape.name, "BM.GPU.A100.8")
        self.assertEqual(shape.gpu_vram_gb, 80)
        self.assertEqual(shape.gpus_per_node, 8)
        self.assertTrue(shape.has_nvlink)
        self.assertTrue(shape.supports_mig)
    
    def test_gpu_shape_str_representation(self):
        """Test string representation of GPU shape"""
        shape = GPUShape.objects.create(
            name="BM.GPU.H100.8",
            gpu_arch=self.sm90_arch,
            gpu_vram_gb=80,
            gpus_per_node=8,
            cpu_memory_gb=2048,
            interconnect_type=self.nvlink_interconnect,
            estimated_cost_per_hour=32.00,
            region="us-ashburn-1",
            local_nvme_gb=6400
        )
        self.assertEqual(str(shape), "BM.GPU.H100.8 (80GB x8)")
    
    def test_gpu_shape_total_gpu_memory_property(self):
        """Test total_gpu_memory_gb property calculation"""
        shape = GPUShape.objects.create(
            name="BM.GPU.A10.4",
            gpu_arch=self.sm80_arch,
            gpu_vram_gb=24,
            gpus_per_node=4,
            cpu_memory_gb=240,
            interconnect_type=self.pcie_interconnect,
            estimated_cost_per_hour=8.50,
            region="us-ashburn-1",
            local_nvme_gb=1600
        )
        self.assertEqual(shape.total_gpu_memory_gb, 96)  # 24 * 4
    
    def test_gpu_shape_memory_per_dollar_hour_property(self):
        """Test memory_per_dollar_hour property calculation"""
        shape = GPUShape.objects.create(
            name="VM.GPU.A10.1",
            gpu_arch=self.sm80_arch,
            gpu_vram_gb=24,
            gpus_per_node=1,
            cpu_memory_gb=120,
            interconnect_type=self.pcie_interconnect,
            estimated_cost_per_hour=2.50,
            region="us-ashburn-1",
            local_nvme_gb=400
        )
        self.assertEqual(shape.memory_per_dollar_hour, 9.6)  # 24 / 2.5
        
        # Test division by zero protection
        shape_free = GPUShape.objects.create(
            name="VM.GPU.Free",
            gpu_arch=self.sm80_arch,
            gpu_vram_gb=24,
            gpus_per_node=1,
            cpu_memory_gb=120,
            interconnect_type=self.pcie_interconnect,
            estimated_cost_per_hour=0.0,  # Free tier
            region="us-ashburn-1",
            local_nvme_gb=400
        )
        self.assertEqual(shape_free.memory_per_dollar_hour, 0)
    
    def test_gpu_shape_performance_score_property(self):
        """Test performance_score property calculation"""
        # Create a high-end H100 shape
        h100_shape = GPUShape.objects.create(
            name="BM.GPU.H100.8",
            gpu_arch=self.sm90_arch,  # SM90 = 3.0 arch score
            gpu_vram_gb=80,  # Above 24GB baseline
            gpus_per_node=8,
            cpu_memory_gb=2048,
            interconnect_type=self.nvlink_interconnect,
            estimated_cost_per_hour=32.00,
            per_gpu_memory_bandwidth_gbps=3350,  # High bandwidth
            per_gpu_compute_tflops_bf16=500.0,  # High compute
            region="us-ashburn-1",
            local_nvme_gb=6400
        )
        
        # Should have a high performance score
        score = h100_shape.performance_score
        self.assertGreater(score, 10.0)  # Should be quite high
        self.assertIsInstance(score, float)
        
        # Create a basic A10 shape
        a10_shape = GPUShape.objects.create(
            name="VM.GPU.A10.1",
            gpu_arch=self.sm80_arch,  # SM80 = 2.0 arch score
            gpu_vram_gb=24,  # Baseline memory
            gpus_per_node=1,
            cpu_memory_gb=120,
            interconnect_type=self.pcie_interconnect,
            estimated_cost_per_hour=2.50,
            per_gpu_memory_bandwidth_gbps=600,  # Lower bandwidth
            per_gpu_compute_tflops_bf16=31.2,  # Lower compute
            region="us-ashburn-1",
            local_nvme_gb=400
        )
        
        # Should have lower performance score than H100
        a10_score = a10_shape.performance_score
        self.assertLess(a10_score, score)
        self.assertGreater(a10_score, 0.5)  # But still reasonable
    
    def test_gpu_shape_unique_name_constraint(self):
        """Test that GPU shape names must be unique"""
        GPUShape.objects.create(
            name="BM.GPU.Unique.8",
            gpu_arch=self.sm80_arch,
            gpu_vram_gb=80,
            gpus_per_node=8,
            cpu_memory_gb=1024,
            interconnect_type=self.nvlink_interconnect,
            estimated_cost_per_hour=24.50,
            region="us-ashburn-1",
            local_nvme_gb=6400
        )
        
        with self.assertRaises(IntegrityError):
            GPUShape.objects.create(
                name="BM.GPU.Unique.8",  # Duplicate name
                gpu_arch=self.sm90_arch,
                gpu_vram_gb=80,
                gpus_per_node=8,
                cpu_memory_gb=2048,
                interconnect_type=self.nvlink_interconnect,
                estimated_cost_per_hour=32.00,
                region="us-west-2",
                local_nvme_gb=6400
            )


class DeploymentOptionTest(TestCase):
    """Test cases for DeploymentOption"""
    
    @classmethod
    def setUpTestData(cls):
        """Set up test data for the entire test class"""
        # Create dependencies
        cls.sm90_arch = GPUArch.objects.create(code="SM90", vendor="NVIDIA")
        cls.nvlink_interconnect = InterconnectType.objects.create(code="nvlink", bandwidth_gbps=600)
        cls.tensor_parallel_strategy = DeploymentStrategy.objects.create(
            code="tensor_parallel",
            description="Tensor parallelism across multiple GPUs"
        )
        
        cls.h100_shape = GPUShape.objects.create(
            name="BM.GPU.H100.8",
            gpu_arch=cls.sm90_arch,
            gpu_vram_gb=80,
            gpus_per_node=8,
            cpu_memory_gb=2048,
            interconnect_type=cls.nvlink_interconnect,
            estimated_cost_per_hour=32.00,
            region="us-ashburn-1",
            local_nvme_gb=6400
        )
        
        cls.llama_family = LLMFamily.objects.create(name="llama")
        cls.fp16_precision = Precision.objects.create(code="fp16", bytes_per_parameter=2)
        
        cls.llama_70b = LLMModel.objects.create(
            name="llama-2-70b",
            family=cls.llama_family,
            num_param_in_billions=70.0,
            num_hidden_layers=80,
            num_attention_heads=64,
            num_key_value_heads=64,
            intermediate_size=28672,
            hidden_size=8192,
            head_dim=128,
            precision=cls.fp16_precision
        )
    
    def test_deployment_option_creation(self):
        """Test basic deployment option creation"""
        option = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            pipeline_parallel_size=1,
            memory_utilization=0.85,
            estimated_cost_per_hour=32.00,
            performance_tier="premium",
            reasoning="8x H100 with tensor parallelism for optimal performance",
            nodes_required=1,
            model=self.llama_70b
        )
        
        self.assertEqual(option.shape, self.h100_shape)
        self.assertEqual(option.strategy, self.tensor_parallel_strategy)
        self.assertEqual(option.tensor_parallel_size, 8)
        self.assertEqual(option.pipeline_parallel_size, 1)
        self.assertEqual(option.memory_utilization, 0.85)
        self.assertEqual(option.performance_tier, "premium")
        self.assertEqual(option.nodes_required, 1)
        self.assertEqual(option.model, self.llama_70b)
    
    def test_deployment_option_without_model(self):
        """Test deployment option creation without specific model (general option)"""
        option = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=4,
            pipeline_parallel_size=1,
            memory_utilization=0.75,
            estimated_cost_per_hour=32.00,
            performance_tier="high",
            reasoning="4x H100 with tensor parallelism for large models",
            nodes_required=1
            # model is None (optional)
        )
        
        self.assertIsNone(option.model)
        self.assertEqual(option.tensor_parallel_size, 4)
    
    def test_deployment_option_str_representation(self):
        """Test string representation of deployment option"""
        option = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            pipeline_parallel_size=1,
            memory_utilization=0.85,
            estimated_cost_per_hour=32.00,
            performance_tier="premium",
            reasoning="Test deployment option",
            nodes_required=1
        )
        
        expected_str = "BM.GPU.H100.8 - tensor_parallel (1 nodes)"
        self.assertEqual(str(option), expected_str)
    
    def test_deployment_option_ordering(self):
        """Test deployment option ordering by created_at descending"""
        # Create options in sequence
        option1 = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=2,
            memory_utilization=0.5,
            estimated_cost_per_hour=16.00,
            performance_tier="basic",
            reasoning="First option",
            nodes_required=1
        )
        
        option2 = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=4,
            memory_utilization=0.7,
            estimated_cost_per_hour=24.00,
            performance_tier="good",
            reasoning="Second option",
            nodes_required=1
        )
        
        option3 = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            memory_utilization=0.9,
            estimated_cost_per_hour=32.00,
            performance_tier="premium",
            reasoning="Third option",
            nodes_required=1
        )
        
        # Get all options - should be in reverse order of creation
        options = list(DeploymentOption.objects.all())
        self.assertEqual(options[0].reasoning, "Third option")
        self.assertEqual(options[1].reasoning, "Second option")
        self.assertEqual(options[2].reasoning, "First option")
    
    def test_deployment_option_performance_tier_choices(self):
        """Test that performance tier validates against choices"""
        # Valid choice should work
        option = DeploymentOption(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            memory_utilization=0.85,
            estimated_cost_per_hour=32.00,
            performance_tier="premium",  # Valid choice
            reasoning="Test option",
            nodes_required=1
        )
        option.full_clean()  # Should not raise ValidationError
        
        # Invalid choice should fail validation
        option_invalid = DeploymentOption(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            memory_utilization=0.85,
            estimated_cost_per_hour=32.00,
            performance_tier="invalid_tier",  # Invalid choice
            reasoning="Test option",
            nodes_required=1
        )
        
        with self.assertRaises(ValidationError):
            option_invalid.full_clean()
    
    def test_deployment_option_cascade_delete(self):
        """Test that deployment options are deleted when related shape is deleted"""
        option = DeploymentOption.objects.create(
            shape=self.h100_shape,
            strategy=self.tensor_parallel_strategy,
            tensor_parallel_size=8,
            memory_utilization=0.85,
            estimated_cost_per_hour=32.00,
            performance_tier="premium",
            reasoning="Test cascade delete",
            nodes_required=1
        )
        
        option_id = option.id
        
        # Delete the shape
        self.h100_shape.delete()
        
        # Option should be deleted due to CASCADE
        with self.assertRaises(DeploymentOption.DoesNotExist):
            DeploymentOption.objects.get(id=option_id)
