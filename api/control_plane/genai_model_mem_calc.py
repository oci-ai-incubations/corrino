import logging
from typing import Dict
from api.models.gen_ai_model import GenAIModel

logger = logging.getLogger('control')

MODEL_MEMORY_SAFETY_MARGIN = 1.2

INFERENCE_ACTIVATION_OVERHEAD_FACTOR = 6.0


class GenAIModelMemoryCalculator:
    """Calculate memory requirements for LLM inference"""

    @staticmethod
    def get_framework_overhead_estimate_in_gb():
        pytorch_cuda_runtime = 1
        model_metadata_computational_graph = 0.5
        memory_fragmentation_buffer = 1
        inference_engine_overhead = 0.8
        return pytorch_cuda_runtime + model_metadata_computational_graph + memory_fragmentation_buffer + inference_engine_overhead

    @staticmethod
    def calculate_memory_requirements(
        model: GenAIModel,
        sequence_length: int,
        batch_size: int,
        kv_bytes_per_element: int = 2,
    ) -> Dict[str, float]:
        """
        Calculate complete memory requirements and breakdown for a model.
        
        Args:
            model: GenAIModel object
            sequence_length: int (max number of tokens per sequence at inference time)
            batch_size: int (max number of sequences processed concurrently)
            
        Returns:
            Dict with detailed memory breakdown including model_weights, kv_cache, 
            activations, framework_overhead, subtotal, safety_margin, and total
        """
        # Calculate base model memory from model parameters
        model_weights_gb = model.num_param_in_billions * 1_000_000_000 * model.precision.bytes_per_parameter / (1024 * 1024 * 1024)
        logger.debug(f"Model weights: {model_weights_gb} GB")
        logger.debug(f"Model Precision Bytes: {model.precision.bytes_per_parameter}")
        # Calculate KV cache memory
        kv_cache_gb = GenAIModelMemoryCalculator.calculate_kv_cache_memory(
            num_layers=model.num_hidden_layers,
            num_kv_heads=model.num_key_value_heads,
            head_dim=(model.head_dim or (model.hidden_size // model.num_attention_heads)),
            sequence_length=sequence_length,
            batch_size=batch_size,
            precision_bytes=kv_bytes_per_element,
        )

        # Calculate activation memory
        activations_gb = GenAIModelMemoryCalculator.calculate_activation_memory(
            sequence_length=sequence_length,
            batch_size=batch_size,
            hidden_size=model.hidden_size,
            precision_bytes=model.precision.bytes_per_parameter
        )

        # Calculate framework overhead
        framework_overhead_gb = GenAIModelMemoryCalculator.get_framework_overhead_estimate_in_gb()

        # Calculate totals
        subtotal = model_weights_gb + kv_cache_gb + activations_gb + framework_overhead_gb
        total = subtotal * MODEL_MEMORY_SAFETY_MARGIN

        return {
            'model_weights': model_weights_gb,
            'kv_cache': kv_cache_gb,
            'activations': activations_gb,
            'framework_overhead': framework_overhead_gb,
            'subtotal': subtotal,
            'safety_margin': total - subtotal,
            'total': total
        }

    @staticmethod
    def calculate_kv_cache_memory(
        num_layers: int,
        num_kv_heads: int,
        head_dim: int,
        sequence_length: int,
        batch_size: int,
        precision_bytes: int = 2
    ) -> float:
        """Calculate cluster-total KV cache memory in GB.

        batch_size = number of sequences (not tokens).
        Returns **cluster total** across all tensor-parallel shards; do NOT
        divide by tensor_parallel_size here.
        """
        # Per-token, per-layer bytes across all shards (K and V)
        bytes_per_token_per_layer = num_kv_heads * head_dim * 2 * precision_bytes  # K+V
        total_tokens = sequence_length * batch_size
        total_bytes = bytes_per_token_per_layer * num_layers * total_tokens
        return total_bytes / (1024 ** 3)

    @staticmethod
    def calculate_activation_memory(
        sequence_length: int,
        batch_size: int,
        hidden_size: int,
        precision_bytes: int = 2
    ) -> float:
        """Estimate cluster-total peak activations for inference in GB.

        Uses a linear-in-tokens approximation suitable for modern inference
        kernels (e.g., FlashAttention), instead of O(seq^2) attention matrices.

        At inference, attention scores aren’t materialized as full seq×seq matrices;
        kernels stream/tilize them, so peak memory scales roughly with total_tokens × hidden_size, not seq².

        batch_size = number of sequences processed concurrently.
        """
        total_tokens = batch_size * sequence_length
        bytes_ = INFERENCE_ACTIVATION_OVERHEAD_FACTOR * total_tokens * hidden_size * precision_bytes
        return bytes_ / (1024 ** 3)