import logging
from django.core.management.base import BaseCommand
from django.db import transaction

from api.models.models import LLMModel, InferenceEngine, GPUShape
from api.models.lookups import Precision, CheckpointFormat, GPUArch, LLMFamily, InterconnectType, DeploymentStrategy

logger = logging.getLogger("corrino")

class Command(BaseCommand):
    help = "Populates initial data for Model Garden (LLM models, inference engines, GPU shapes)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreation of data (deletes existing)',
        )

    def handle(self, *args, **options):
        force = options.get('force', False)
        
        try:
            with transaction.atomic():
                self.populate_lookup_data(force)
                self.populate_gpu_shapes(force)
                self.populate_inference_engines(force) 
                self.populate_llm_models(force)
                
            self.stdout.write(
                self.style.SUCCESS('Successfully populated Model Garden data')
            )
        except Exception as e:
            logger.error(f"Error populating Model Garden data: {e}")
            self.stdout.write(
                self.style.ERROR(f'Failed to populate data: {e}')
            )

    def populate_lookup_data(self, force=False):
        """Populate the lookup tables first"""
        
        # GPU Architectures
        gpu_archs = [
            {'code': 'SM75', 'vendor': 'NVIDIA'},  # T4, RTX 20/30 series
            {'code': 'SM80', 'vendor': 'NVIDIA'},  # A100, A10
            {'code': 'SM89', 'vendor': 'NVIDIA'},  # L40S  
            {'code': 'SM90', 'vendor': 'NVIDIA'},  # H100, H200
            {'code': 'MI300X', 'vendor': 'AMD'},
        ]
        
        for arch_data in gpu_archs:
            obj, created = GPUArch.objects.get_or_create(
                code=arch_data['code'],
                defaults=arch_data
            )
            if created:
                self.stdout.write(f"Created GPU architecture: {arch_data['code']}")

        # Interconnect Types
        interconnect_types = [
            {'code': 'none', 'bandwidth_gbps': None},
            {'code': 'pcie', 'bandwidth_gbps': 64},  # PCIe Gen4 x16
            {'code': 'nvlink', 'bandwidth_gbps': 600},  # NVLink 3.0
            {'code': 'nvlink4', 'bandwidth_gbps': 1800},  # NVLink 4.0
            {'code': 'infinity_fabric', 'bandwidth_gbps': 3200},  # AMD Infinity Fabric
        ]
        
        for interconnect_data in interconnect_types:
            obj, created = InterconnectType.objects.get_or_create(
                code=interconnect_data['code'],
                defaults=interconnect_data
            )
            if created:
                self.stdout.write(f"Created interconnect type: {interconnect_data['code']}")

        # Deployment Strategies
        deployment_strategies = [
            {'code': 'mig', 'description': 'Multi-Instance GPU deployment'},
            {'code': 'single_gpu', 'description': 'Single GPU deployment'},
            {'code': 'tensor_parallel', 'description': 'Tensor parallelism across multiple GPUs'},
            {'code': 'pipeline_parallel', 'description': 'Pipeline parallelism across multiple GPUs'},
            {'code': 'hybrid_parallel', 'description': 'Hybrid tensor and pipeline parallelism'},
        ]
        
        for strategy_data in deployment_strategies:
            obj, created = DeploymentStrategy.objects.get_or_create(
                code=strategy_data['code'],
                defaults=strategy_data
            )
            if created:
                self.stdout.write(f"Created deployment strategy: {strategy_data['code']}")

        # Precisions
        precisions_data = [
            {'code': 'bfloat16', 'bytes_per_parameter': 2},
            {'code': 'float16', 'bytes_per_parameter': 2},
            {'code': 'float32', 'bytes_per_parameter': 4},
            {'code': 'int8', 'bytes_per_parameter': 1},
            {'code': 'int4', 'bytes_per_parameter': 0.5},
        ]
        
        for precision_data in precisions_data:
            obj, created = Precision.objects.get_or_create(
                code=precision_data['code'],
                defaults=precision_data
            )
            if created:
                self.stdout.write(f"Created precision: {precision_data['code']}")

        # Checkpoint Formats
        formats = ['safetensors', 'gguf', 'trt_plan', 'pytorch']
        for fmt in formats:
            obj, created = CheckpointFormat.objects.get_or_create(code=fmt)
            if created:
                self.stdout.write(f"Created checkpoint format: {fmt}")

        # LLM Families
        families = ['LlamaForCausalLM', 'MistralForCausalLM', 'Qwen2ForCausalLM']
        for family in families:
            obj, created = LLMFamily.objects.get_or_create(name=family)
            if created:
                self.stdout.write(f"Created LLM family: {family}")

    def populate_gpu_shapes(self, force=False):
        """Populate OCI GPU shapes"""
        
        if force:
            GPUShape.objects.all().delete()
            self.stdout.write("Cleared existing GPU shapes")
        
        # Get interconnect types
        none_interconnect = InterconnectType.objects.get(code='none')
        pcie_interconnect = InterconnectType.objects.get(code='pcie')
        nvlink_interconnect = InterconnectType.objects.get(code='nvlink')
        nvlink4_interconnect = InterconnectType.objects.get(code='nvlink4')
        infinity_fabric_interconnect = InterconnectType.objects.get(code='infinity_fabric')
        
        shapes = [
            # Single GPU VM shapes
            {
                'name': 'VM.GPU3.1',
                'gpu_arch': GPUArch.objects.get(code='SM75'),
                'vram_gb': 16,
                'gpus_per_node': 1,
                'system_memory_gb': 90,
                'interconnect_type': none_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 1.5,
                'has_nvlink': False,
                'supports_mig': True,
                'availability_tier': 'high',
                'memory_bandwidth_gbps': 320,  # T4: 320 GB/s
                'compute_tflops': 65.0,  # T4: ~65 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 480
            },
            {
                'name': 'VM.GPU.A10.1',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 24,
                'gpus_per_node': 1,
                'system_memory_gb': 240,
                'interconnect_type': none_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 2.0,
                'has_nvlink': False,
                'supports_mig': True,
                'availability_tier': 'high',
                'memory_bandwidth_gbps': 600,  # A10: 600 GB/s
                'compute_tflops': 125.0,  # A10: ~125 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 480
            },
            
            # Multi-GPU VM shapes
            {
                'name': 'VM.GPU3.2',
                'gpu_arch': GPUArch.objects.get(code='SM75'),
                'vram_gb': 16,
                'gpus_per_node': 2,
                'system_memory_gb': 180,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 3.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'high',
                'memory_bandwidth_gbps': 320,  # T4: 320 GB/s
                'compute_tflops': 65.0,  # T4: ~65 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 960
            },
            {
                'name': 'VM.GPU.A10.2',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 24,
                'gpus_per_node': 2,
                'system_memory_gb': 480,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 4.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'high',
                'memory_bandwidth_gbps': 600,  # A10: 600 GB/s
                'compute_tflops': 125.0,  # A10: ~125 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 960
            },
            {
                'name': 'VM.GPU3.4',
                'gpu_arch': GPUArch.objects.get(code='SM75'),
                'vram_gb': 16,
                'gpus_per_node': 4,
                'system_memory_gb': 360,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 6.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'medium',
                'memory_bandwidth_gbps': 320,  # T4: 320 GB/s
                'compute_tflops': 65.0,  # T4: ~65 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 1920
            },
            
            # Bare metal shapes
            {
                'name': 'BM.GPU.A10.4',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 24,
                'gpus_per_node': 4,
                'system_memory_gb': 1024,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 8.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'medium',
                'memory_bandwidth_gbps': 600,  # A10: 600 GB/s
                'compute_tflops': 125.0,  # A10: ~125 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 3800
            },
            {
                'name': 'BM.GPU3.8',
                'gpu_arch': GPUArch.objects.get(code='SM75'),
                'vram_gb': 16,
                'gpus_per_node': 8,
                'system_memory_gb': 768,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': None,
                'estimated_cost_per_hour': 12.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'medium',
                'memory_bandwidth_gbps': 320,  # T4: 320 GB/s
                'compute_tflops': 65.0,  # T4: ~65 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.L40S.4',
                'gpu_arch': GPUArch.objects.get(code='SM89'),
                'vram_gb': 48,
                'gpus_per_node': 4,
                'system_memory_gb': 1024,
                'interconnect_type': pcie_interconnect,
                'rdma_bandwidth_gbps': 800,
                'estimated_cost_per_hour': 10.0,
                'has_nvlink': False,
                'supports_mig': False,
                'availability_tier': 'medium',
                'memory_bandwidth_gbps': 864,  # L40S: 864 GB/s
                'compute_tflops': 183.0,  # L40S: ~183 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 3800
            },
            {
                'name': 'BM.GPU4.8',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 40,
                'gpus_per_node': 8,
                'system_memory_gb': 2048,
                'interconnect_type': nvlink_interconnect,
                'rdma_bandwidth_gbps': 1600,
                'estimated_cost_per_hour': 20.0,
                'has_nvlink': True,
                'supports_mig': False,
                'availability_tier': 'low',
                'memory_bandwidth_gbps': 1555,  # A100 40GB: 1555 GB/s
                'compute_tflops': 312.0,  # A100: ~312 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.A100-v2.8',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 80,
                'gpus_per_node': 8,
                'system_memory_gb': 2048,
                'interconnect_type': nvlink_interconnect,
                'rdma_bandwidth_gbps': 1600,
                'estimated_cost_per_hour': 32.0,
                'has_nvlink': True,
                'supports_mig': False,
                'availability_tier': 'medium',
                'memory_bandwidth_gbps': 2039,  # A100 80GB: 2039 GB/s
                'compute_tflops': 312.0,  # A100: ~312 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.H100.8',
                'gpu_arch': GPUArch.objects.get(code='SM90'),
                'vram_gb': 80,
                'gpus_per_node': 8,
                'system_memory_gb': 2048,
                'interconnect_type': nvlink4_interconnect,
                'rdma_bandwidth_gbps': 3200,
                'estimated_cost_per_hour': 48.0,
                'has_nvlink': True,
                'supports_mig': False,
                'availability_tier': 'low',
                'memory_bandwidth_gbps': 3350,  # H100: 3350 GB/s
                'compute_tflops': 989.0,  # H100: ~989 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.H200.8',
                'gpu_arch': GPUArch.objects.get(code='SM90'),
                'vram_gb': 141,
                'gpus_per_node': 8,
                'system_memory_gb': 3072,
                'interconnect_type': nvlink4_interconnect,
                'rdma_bandwidth_gbps': 3200,
                'estimated_cost_per_hour': 64.0,
                'has_nvlink': True,
                'supports_mig': False,
                'availability_tier': 'low',
                'memory_bandwidth_gbps': 4800,  # H200: 4800 GB/s
                'compute_tflops': 989.0,  # H200: ~989 TFLOPS (same compute as H100, more memory)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.MI300X.8',
                'gpu_arch': GPUArch.objects.get(code='MI300X'),
                'vram_gb': 192,
                'gpus_per_node': 8,
                'system_memory_gb': 2048,
                'interconnect_type': infinity_fabric_interconnect,
                'rdma_bandwidth_gbps': 3200,
                'estimated_cost_per_hour': 56.0,
                'has_nvlink': True,  # Infinity Fabric provides similar capabilities
                'supports_mig': False,
                'availability_tier': 'low',
                'memory_bandwidth_gbps': 5200,  # MI300X: 5200 GB/s
                'compute_tflops': 653.0,  # MI300X: ~653 TFLOPS (mixed precision)
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            }
        ]
        
        for shape_data in shapes:
            obj, created = GPUShape.objects.get_or_create(
                name=shape_data['name'],
                defaults=shape_data
            )
            if created:
                self.stdout.write(f"Created GPU shape: {shape_data['name']}")

    def populate_inference_engines(self, force=False):
        """Populate inference engines"""
        
        if force:
            InferenceEngine.objects.all().delete()
            self.stdout.write("Cleared existing inference engines")
        
        # Get lookup objects
        sm80_arch = GPUArch.objects.get(code='SM80')
        sm90_arch = GPUArch.objects.get(code='SM90')
        llama_family = LLMFamily.objects.get(name='LlamaForCausalLM')
        
        engines = [
            {
                'name': 'vLLM',
                'version': '0.9.1',
                'tp_support': True,
                'pp_support': True,
                'multinode_tp_support': True,
                'needs_nvlink_for_tp': True,
                'needs_rdma_for_xnode': True,
                'container_image': 'docker.io/vllm/vllm-openai:v0.9.1',
                'docs_url': 'https://docs.vllm.ai/',
                'supported_families': [llama_family],
                'supported_precisions': list(Precision.objects.all()),
                'supported_chk_formats': [CheckpointFormat.objects.get(code='safetensors')],
                'supported_gpu_arches': [sm80_arch, sm90_arch]
            }
        ]
        
        for engine_data in engines:
            # Extract many-to-many field data
            supported_families = engine_data.pop('supported_families')
            supported_precisions = engine_data.pop('supported_precisions')
            supported_chk_formats = engine_data.pop('supported_chk_formats')
            supported_gpu_arches = engine_data.pop('supported_gpu_arches')
            
            obj, created = InferenceEngine.objects.get_or_create(
                name=engine_data['name'],
                defaults=engine_data
            )
            
            if created:
                # Set many-to-many relationships
                obj.supported_families.set(supported_families)
                obj.supported_precisions.set(supported_precisions)
                obj.supported_chk_formats.set(supported_chk_formats)
                obj.supported_gpu_arches.set(supported_gpu_arches)
                self.stdout.write(f"Created inference engine: {engine_data['name']}")

    def populate_llm_models(self, force=False):
        """Populate LLM models"""
        
        if force:
            LLMModel.objects.all().delete()
            self.stdout.write("Cleared existing LLM models")
        
        llama_family = LLMFamily.objects.get(name='LlamaForCausalLM')
        bfloat16_precision = Precision.objects.get(code='bfloat16')
        
        models = [
            {
                'name': 'meta-llama/Llama-3.1-8B-Instruct',
                'family': llama_family,
                'num_param_in_billions': 8.0,
                'num_hidden_layers': 32,
                'num_attention_heads': 32,
                'num_key_value_heads': 8,
                'intermediate_size': 14336,
                'hidden_size': 4096,
                'head_dim': 128,
                'precision': bfloat16_precision
            },
            {
                'name': 'meta-llama/Llama-3.1-70B-Instruct', 
                'family': llama_family,
                'num_param_in_billions': 70.0,
                'num_hidden_layers': 80,
                'num_attention_heads': 64,
                'num_key_value_heads': 8,
                'intermediate_size': 28672,
                'hidden_size': 8192,
                'head_dim': 128,
                'precision': bfloat16_precision
            },
            {
                'name': 'meta-llama/Llama-3.1-405B-Instruct', 
                'family': llama_family,
                'num_param_in_billions': 405.0,
                'num_hidden_layers': 126,
                'num_attention_heads': 128,
                'num_key_value_heads': 8,
                'intermediate_size': 53248,
                'hidden_size': 16384,
                'head_dim': 128,
                'precision': bfloat16_precision
            }
        ]
        
        for model_data in models:
            obj, created = LLMModel.objects.get_or_create(
                name=model_data['name'],
                defaults=model_data
            )
            
            if created:
                self.stdout.write(f"Created LLM model: {model_data['name']}")