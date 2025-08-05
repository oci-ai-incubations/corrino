import logging
from typing import Dict
from api.models.gen_ai_model import GenAIModel

logger = logging.getLogger('control')

MODEL_MEMORY_SAFETY_MARGIN = 1.2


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
    def calculate_memory_requirements(model: GenAIModel, sequence_length: int, batch_size: int) -> Dict[str, float]:
        """
        Calculate complete memory requirements and breakdown for a model.
        
        Args:
            model: GenAIModel object
            sequence_length: int (number of tokens in a sequence at inference time)
            batch_size: int (number of tokens in a batch at inference time)
            
        Returns:
            Dict with detailed memory breakdown including model_weights, kv_cache, 
            activations, framework_overhead, subtotal, safety_margin, and total
        """
        # Calculate base model memory from model parameters
        model_weights_gb = model.num_param_in_billions * 1_000_000_000 * model.precision.bytes_per_parameter / (1024 * 1024 * 1024)

        # Calculate KV cache memory
        kv_cache_gb = GenAIModelMemoryCalculator.calculate_kv_cache_memory(
            num_layers=model.num_hidden_layers,
            num_kv_heads=model.num_key_value_heads,
            head_dim=model.head_dim,
            sequence_length=sequence_length,
            batch_size=batch_size,
            precision_bytes=model.precision.bytes_per_parameter
        )

        # Calculate activation memory
        activations_gb = GenAIModelMemoryCalculator.calculate_activation_memory(
            num_attention_heads=model.num_attention_heads,
            sequence_length=sequence_length,
            batch_size=batch_size,
            hidden_size=model.hidden_size,
            intermediate_size=model.intermediate_size,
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
        """Calculate KV cache memory in GB"""
        # Multiplying by 2 because this calculation applies to both key and value vectors.
        bytes_per_token = num_kv_heads * head_dim * 2 * precision_bytes  # K + V
        total_bytes = bytes_per_token * num_layers * sequence_length * batch_size
        return total_bytes / (1024**3)

    @staticmethod
    def calculate_activation_memory(
        num_attention_heads: int,
        sequence_length: int,
        batch_size: int,
        hidden_size: int,
        intermediate_size: int,
        precision_bytes: int = 2
    ) -> float:
        """Calculate activation memory in GB"""
        # Attention scores: [batch, heads, seq, seq]
        attention_bytes = batch_size * num_attention_heads * sequence_length * sequence_length * precision_bytes

        # FFN intermediate: [batch, seq, intermediate_size]
        ffn_bytes = batch_size * sequence_length * intermediate_size * precision_bytes

        # Other activations: [batch, seq, hidden_size]
        other_bytes = batch_size * sequence_length * hidden_size * precision_bytes

        peak_bytes = max(attention_bytes, ffn_bytes) + other_bytes
        return peak_bytes / (1024**3)