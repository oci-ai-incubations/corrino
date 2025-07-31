import logging
from django.core.management.base import BaseCommand
from django.db import transaction

from api.models.models import LLMModel, InferenceEngine, GPUShape
from api.models.lookups import Precision, CheckpointFormat, GPUArch, LLMFamily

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
            {'code': 'SM80', 'vendor': 'NVIDIA'},  # A100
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

        # Precisions
        precisions = ['bf16', 'fp16', 'fp8', 'int8', 'int4']
        for precision in precisions:
            obj, created = Precision.objects.get_or_create(code=precision)
            if created:
                self.stdout.write(f"Created precision: {precision}")

        # Checkpoint Formats
        formats = ['safetensors', 'gguf', 'trt_plan', 'pytorch']
        for fmt in formats:
            obj, created = CheckpointFormat.objects.get_or_create(code=fmt)
            if created:
                self.stdout.write(f"Created checkpoint format: {fmt}")

        # LLM Families
        families = ['llama', 'mistral', 'falcon', 'gemma', 'qwen']
        for family in families:
            obj, created = LLMFamily.objects.get_or_create(name=family)
            if created:
                self.stdout.write(f"Created LLM family: {family}")

    def populate_gpu_shapes(self, force=False):
        """Populate OCI GPU shapes"""
        
        if force:
            GPUShape.objects.all().delete()
            self.stdout.write("Cleared existing GPU shapes")
        
        shapes = [
            {
                'name': 'BM.GPU.A10.4',
                'gpu_arch': GPUArch.objects.get(code='SM80'),
                'vram_gb': 96,  # 4 x 24GB
                'gpus_per_node': 4,
                'nvlink': True,
                'rdma': True,
                'region': 'us-ashburn-1',
                'local_nvme_gb': 3800
            },
            {
                'name': 'BM.GPU.H100.8',
                'gpu_arch': GPUArch.objects.get(code='SM90'),
                'vram_gb': 640,  # 8 x 80GB
                'gpus_per_node': 8,
                'nvlink': True,
                'rdma': True,
                'region': 'us-ashburn-1',
                'local_nvme_gb': 7600
            },
            {
                'name': 'BM.GPU.H200.8',
                'gpu_arch': GPUArch.objects.get(code='SM90'),
                'vram_gb': 1152,  # 8 x 144GB
                'gpus_per_node': 8,
                'nvlink': True,
                'rdma': True,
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
        llama_family = LLMFamily.objects.get(name='llama')
        mistral_family = LLMFamily.objects.get(name='mistral')
        
        engines = [
            {
                'name': 'vLLM',
                'version': '0.6.0',
                'tp_support': True,
                'pp_support': True,
                'multinode_tp_support': True,
                'needs_nvlink_for_tp': True,
                'needs_rdma_for_xnode': True,
                'container_image': 'vllm/vllm-openai:v0.6.0',
                'docs_url': 'https://docs.vllm.ai/',
                'supported_families': [llama_family, mistral_family],
                'supported_precisions': list(Precision.objects.all()),
                'supported_chk_formats': [CheckpointFormat.objects.get(code='safetensors')],
                'supported_gpu_arches': [sm80_arch, sm90_arch]
            },
            {
                'name': 'TensorRT-LLM',
                'version': '0.12.0',
                'tp_support': True,
                'pp_support': True,
                'multinode_tp_support': True,
                'needs_nvlink_for_tp': True,
                'needs_rdma_for_xnode': True,
                'container_image': 'nvcr.io/nvidia/tritonserver:24.07-trtllm-python-py3',
                'docs_url': 'https://nvidia.github.io/TensorRT-LLM/',
                'supported_families': [llama_family, mistral_family],
                'supported_precisions': list(Precision.objects.filter(code__in=['fp16', 'int8', 'int4'])),
                'supported_chk_formats': [CheckpointFormat.objects.get(code='trt_plan')],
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
        
        llama_family = LLMFamily.objects.get(name='llama')
        
        models = [
            {
                'name': 'meta-llama/Llama-3.1-8B-Instruct',
                'family': llama_family,
                'num_param_in_billions': 8.0,
                'num_hidden_layers': 32,
                'num_attention_heads': 32,
                'num_key_value_heads': 8,
                'hidden_size': 4096,
                'head_dim': 128,
                'max_position_embeddings': 131072,
                'torch_dtype': 'bfloat16',
                'checkpoint_format': 'safetensors',
                'checkpoint_formats': [CheckpointFormat.objects.get(code='safetensors')],
                'available_precisions': list(Precision.objects.filter(code__in=['bf16', 'fp16', 'int8', 'int4']))
            },
            {
                'name': 'meta-llama/Llama-3.1-70B-Instruct', 
                'family': llama_family,
                'num_param_in_billions': 70.0,
                'num_hidden_layers': 80,
                'num_attention_heads': 64,
                'num_key_value_heads': 8,
                'hidden_size': 8192,
                'head_dim': 128,
                'max_position_embeddings': 131072,
                'torch_dtype': 'bfloat16',
                'checkpoint_format': 'safetensors',
                'checkpoint_formats': [CheckpointFormat.objects.get(code='safetensors')],
                'available_precisions': list(Precision.objects.filter(code__in=['bf16', 'fp16', 'int8', 'int4']))
            }
        ]
        
        for model_data in models:
            # Extract many-to-many field data
            checkpoint_formats = model_data.pop('checkpoint_formats')
            available_precisions = model_data.pop('available_precisions')
            
            obj, created = LLMModel.objects.get_or_create(
                name=model_data['name'],
                defaults=model_data
            )
            
            if created:
                # Set many-to-many relationships
                obj.checkpoint_formats.set(checkpoint_formats)
                obj.available_precisions.set(available_precisions)
                self.stdout.write(f"Created LLM model: {model_data['name']}")