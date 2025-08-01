import logging
from api.models.models import LLMModel

logger = logging.getLogger('control')


class ModelGarden(object):

    @classmethod
    def bytes_to_gb(cls, bytes: int):
        """"
        Convert bytes to GB.
        Args:
            bytes: int (number of bytes)
        Returns:
            int: number of GB
        """
        return bytes / (1024 * 1024 * 1024)


    @classmethod
    def get_kv_cache_memory_requirements(cls, model: LLMModel, sequence_length_in_bytes: int, batch_size_in_bytes: int):
        """"
        Compute the memory requirements for the KV cache.
        Args:
            model: LLMModel (LLMModel object)
            sequence_length_in_bytes: int (number of bytes in a sequence at inference time)
            batch_size_in_bytes: int (number of bytes in a batch at inference time)
        Returns:
            int: memory requirements in bytes
        """
        #batch_size - runtime parameter
        #sequence_length - runtime parameter
        #number of transformer layers - num_hidden_layers
        # number of key/value heads - num_key_value_heads
        # dimension of each head - head_dim
        # 2 - factor for both the key and the value tensor
        # bytes per parameter (data-type width) 1 = int8, 2 = fp16
        return batch_size_in_bytes * sequence_length_in_bytes * model.num_hidden_layers * model.num_key_value_heads * model.head_dim * 2 * model.precision.bytes_per_parameter 


    @classmethod
    def get_activation_memory_requirements(cls, model: LLMModel, sequence_length_in_bytes: int, batch_size_in_bytes: int):
        """"
        Compute the memory requirements for the activations.
        Args:
            model: LLMModel (LLMModel object)
            sequence_length: int (number of tokens in a sequence at inference time)
            batch_size: int (number of tokens in a batch at inference time)
        Returns:
            int: memory requirements in GB
        """
        attention_scores =  batch_size_in_bytes * model.num_attention_heads * sequence_length_in_bytes  * sequence_length_in_bytes * model.precision.bytes_per_parameter
        feed_forward_intermediate = batch_size_in_bytes * sequence_length_in_bytes * model.intermediate_size * model.precision.bytes_per_parameter
        return attention_scores + feed_forward_intermediate
    
    @classmethod
    def get_framework_overhead_estimate_in_gb(cls):
        pytorch_cuda_runtime = 1
        model_metadata_computational_graph = 0.5
        memory_fragmentation_buffer = 1
        inference_engine_overhead = 0.8
        return pytorch_cuda_runtime + model_metadata_computational_graph + memory_fragmentation_buffer + inference_engine_overhead

    @classmethod
    def compute_model_size(cls, model: LLMModel, sequence_length: int, batch_size: int):
        """"
        Compute the memory requirements for a model.
        Args:
            model: LLMModel (LLMModel object)
            sequence_length: int (number of tokens in a sequence at inference time)
            batch_size: int (number of tokens in a batch at inference time)
        Returns:
            int: memory requirements in GB
        """
        kv_cache_memory_requirements_in_bytes = cls.get_kv_cache_memory_requirements(model, sequence_length, batch_size)
        kv_cache_memory_requirements_in_gb = cls.bytes_to_gb(kv_cache_memory_requirements_in_bytes)
        base_model_memory_requirements_in_gb = model.num_param_in_billions * 1_000_000_000 * model.precision.bytes_per_parameter / (1024 * 1024 * 1024)
        activation_memory_requirements_in_gb = cls.bytes_to_gb(cls.get_activation_memory_requirements(model, sequence_length, batch_size))
        framework_overhead_estimate_in_gb = cls.get_framework_overhead_estimate_in_gb()
        memory_requirements = base_model_memory_requirements_in_gb + kv_cache_memory_requirements_in_gb + activation_memory_requirements_in_gb + framework_overhead_estimate_in_gb
        memory_requirements_with_safety_margin = memory_requirements * 1.2
        return memory_requirements_with_safety_margin
    

    @classmethod    
    def get_model_garden_model_by_id(cls, model_id: int):
        pass