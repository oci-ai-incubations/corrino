import logging
import math
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from api.models.models import LLMModel, GPUShape, DeploymentOption
from api.models.lookups import InterconnectType, DeploymentStrategy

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


class LLMMemoryCalculator:
    """Calculate memory requirements for LLM inference"""
    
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
    
    @staticmethod
    def calculate_total_memory(
        model_size_gb: float,
        num_layers: int,
        num_kv_heads: int,
        num_attention_heads: int,
        head_dim: int,
        hidden_size: int,
        intermediate_size: int,
        sequence_length: int,
        batch_size: int,
        framework_overhead_gb: float = 2.0,
        safety_margin: float = 0.2
    ) -> Dict[str, float]:
        """Calculate complete memory breakdown"""
        
        kv_cache = LLMMemoryCalculator.calculate_kv_cache_memory(
            num_layers, num_kv_heads, head_dim, sequence_length, batch_size
        )
        
        activations = LLMMemoryCalculator.calculate_activation_memory(
            num_attention_heads, sequence_length, batch_size, 
            hidden_size, intermediate_size
        )
        
        subtotal = model_size_gb + kv_cache + activations + framework_overhead_gb
        total = subtotal * (1 + safety_margin)
        
        return {
            'model_weights': model_size_gb,
            'kv_cache': kv_cache,
            'activations': activations,
            'framework_overhead': framework_overhead_gb,
            'subtotal': subtotal,
            'safety_margin': total - subtotal,
            'total': total
        }


@dataclass
class DeploymentOptionData:
    """Data class to represent deployment option data before saving to DB"""
    shape: GPUShape
    strategy: str
    tensor_parallel_size: int
    pipeline_parallel_size: int
    memory_utilization: float
    estimated_cost_per_hour: float
    performance_tier: str
    reasoning: str
    nodes_required: int = 1


class LLMGPUSelector:
    """Main class for selecting optimal GPU configurations for LLM deployment"""
    
    def __init__(self, shapes: List[GPUShape] = None):
        self.shapes = shapes or list(GPUShape.objects.all())
    
    def select_gpu_configurations(
        self,
        total_memory_gb: float,
        cost_priority: str = "balanced",  # "cost", "performance", "balanced"
        max_nodes: int = 4,
        exclude_shapes: List[str] = None,
        availability_requirements: str = "medium"  # "high", "medium", "low"
    ) -> List[Tuple[DeploymentOptionData, float]]:
        """
        Select optimal GPU configurations for LLM deployment
        
        Args:
            total_memory_gb: Total memory requirement for the model
            cost_priority: Optimization priority
            max_nodes: Maximum number of nodes to consider
            exclude_shapes: Shape names to exclude
            availability_requirements: Minimum availability tier required
        
        Returns:
            List of viable deployment options, sorted by suitability
        """
        exclude_shapes = exclude_shapes or []
        viable_options = []
        
        # Filter shapes by availability
        available_shapes = [
            shape for shape in self.shapes 
            if shape.name not in exclude_shapes
            and self._meets_availability_requirement(shape.availability_tier, availability_requirements)
        ]
        
        # Strategy 1: MIG deployment (for very small models)
        if total_memory_gb <= 8:
            mig_options = self._get_mig_options(available_shapes, total_memory_gb)
            viable_options.extend(mig_options)
        
        # Strategy 2: Single GPU deployment
        single_gpu_options = self._get_single_gpu_options(available_shapes, total_memory_gb)
        viable_options.extend(single_gpu_options)
        
        # Strategy 3: Single-node multi-GPU deployment
        single_node_options = self._get_single_node_options(available_shapes, total_memory_gb)
        viable_options.extend(single_node_options)
        
        # Strategy 4: Multi-node deployment
        if max_nodes > 1:
            multi_node_options = self._get_multi_node_options(
                available_shapes, total_memory_gb, max_nodes
            )
            viable_options.extend(multi_node_options)
        
        # Score and sort options
        scored_options = self._score_options(viable_options, cost_priority)
        return sorted(scored_options, key=lambda x: x[1], reverse=True)
    
    def _meets_availability_requirement(self, shape_tier: str, required_tier: str) -> bool:
        """Check if shape meets availability requirements"""
        tier_values = {"high": 3, "medium": 2, "low": 1}
        return tier_values[shape_tier] >= tier_values[required_tier]
    
    def _get_mig_options(self, shapes: List[GPUShape], memory_gb: float) -> List[DeploymentOptionData]:
        """Get MIG deployment options"""
        options = []
        for shape in shapes:
            if shape.supports_mig and shape.vram_gb >= memory_gb:
                utilization = memory_gb / shape.vram_gb
                
                # Calculate fractional cost (assuming MIG allows sharing)
                fraction_used = max(0.125, memory_gb / shape.vram_gb)  # Min 1/8 slice
                fractional_cost = shape.estimated_cost_per_hour * fraction_used
                
                options.append(DeploymentOptionData(
                    shape=shape,
                    strategy="mig",
                    tensor_parallel_size=1,
                    pipeline_parallel_size=1,
                    memory_utilization=utilization,
                    estimated_cost_per_hour=fractional_cost,
                    performance_tier="good",
                    reasoning=f"MIG slice using {fraction_used:.2f} of GPU capacity",
                    nodes_required=1
                ))
        return options
    
    def _get_single_gpu_options(self, shapes: List[GPUShape], memory_gb: float) -> List[DeploymentOptionData]:
        """Get single GPU deployment options"""
        options = []
        for shape in shapes:
            if shape.gpus_per_node == 1 and shape.vram_gb >= memory_gb:
                utilization = memory_gb / shape.vram_gb
                
                # Skip if utilization is too low (wasteful) unless no other options
                if utilization < 0.3:
                    continue
                
                options.append(DeploymentOptionData(
                    shape=shape,
                    strategy="single_gpu",
                    tensor_parallel_size=1,
                    pipeline_parallel_size=1,
                    memory_utilization=utilization,
                    estimated_cost_per_hour=shape.estimated_cost_per_hour,
                    performance_tier=self._get_performance_tier(shape),
                    reasoning="Single GPU deployment - no parallelism needed",
                    nodes_required=1
                ))
        return options
    
    def _get_single_node_options(self, shapes: List[GPUShape], memory_gb: float) -> List[DeploymentOptionData]:
        """Get single-node multi-GPU deployment options"""
        options = []
        for shape in shapes:
            if shape.gpus_per_node > 1 and shape.total_gpu_memory_gb >= memory_gb:
                utilization = memory_gb / shape.total_gpu_memory_gb
                
                # Skip if utilization is too low unless it's the smallest viable option
                if utilization < 0.4 and memory_gb < shape.total_gpu_memory_gb * 0.5:
                    continue
                
                # Choose parallelism strategy based on interconnect and GPU distribution
                if shape.has_nvlink or shape.interconnect_type.code == "infinity_fabric":
                    # Prefer tensor parallelism for high-bandwidth interconnects
                    strategy = "tensor_parallel"
                    tensor_parallel = shape.gpus_per_node
                    pipeline_parallel = 1
                    reasoning = f"Tensor parallelism across {shape.gpus_per_node} GPUs with {shape.interconnect_type.code}"
                else:
                    # Use pipeline parallelism for shapes without NVLink (like L40S)
                    strategy = "pipeline_parallel"
                    tensor_parallel = 1
                    pipeline_parallel = shape.gpus_per_node
                    reasoning = f"Pipeline parallelism across {shape.gpus_per_node} GPUs (no NVLink)"
                
                options.append(DeploymentOptionData(
                    shape=shape,
                    strategy=strategy,
                    tensor_parallel_size=tensor_parallel,
                    pipeline_parallel_size=pipeline_parallel,
                    memory_utilization=utilization,
                    estimated_cost_per_hour=shape.estimated_cost_per_hour,
                    performance_tier=self._get_performance_tier(shape),
                    reasoning=reasoning,
                    nodes_required=1
                ))
        return options
    
    def _get_multi_node_options(self, shapes: List[GPUShape], memory_gb: float, max_nodes: int) -> List[DeploymentOptionData]:
        """Get multi-node deployment options"""
        options = []
        
        # Only consider multi-GPU shapes for multi-node deployment
        multi_gpu_shapes = [s for s in shapes if s.gpus_per_node > 1]
        
        for shape in multi_gpu_shapes:
            for num_nodes in range(2, max_nodes + 1):
                total_memory = shape.total_gpu_memory_gb * num_nodes
                if total_memory >= memory_gb:
                    utilization = memory_gb / total_memory
                    
                    # Skip very low utilization multi-node setups
                    if utilization < 0.3:
                        continue
                    
                    options.append(DeploymentOptionData(
                        shape=shape,
                        strategy="hybrid_parallel",
                        tensor_parallel_size=shape.gpus_per_node,
                        pipeline_parallel_size=num_nodes,
                        memory_utilization=utilization,
                        estimated_cost_per_hour=shape.estimated_cost_per_hour * num_nodes,
                        performance_tier=self._get_performance_tier(shape),
                        reasoning=f"Hybrid parallelism: {shape.gpus_per_node} tensor × {num_nodes} pipeline",
                        nodes_required=num_nodes
                    ))
        return options
    
    def _get_performance_tier(self, shape: GPUShape) -> str:
        """Determine performance tier based on GPU shape's performance score"""
        score = shape.performance_score
        
        if score >= 4.0:
            return "premium"
        elif score >= 3.0:
            return "high"
        elif score >= 2.0:
            return "good"
        else:
            return "basic"
    
    def _score_options(self, options: List[DeploymentOptionData], priority: str) -> List[Tuple[DeploymentOptionData, float]]:
        """Score deployment options based on priority"""
        scored = []
        
        for option in options:
            # Memory efficiency score (0-1)
            if option.memory_utilization > 0.9:
                memory_score = 0.5  # Too tight
            elif option.memory_utilization > 0.7:
                memory_score = 1.0  # Optimal
            elif option.memory_utilization > 0.5:
                memory_score = 0.8  # Good
            else:
                memory_score = 0.4  # Wasteful
            
            # Cost efficiency score (0-1)
            cost_score = 1.0 / (1.0 + option.estimated_cost_per_hour / 10.0)
            
            # Performance score (0-1)
            perf_mapping = {"premium": 1.0, "high": 0.8, "good": 0.6, "basic": 0.4}
            perf_score = perf_mapping.get(option.performance_tier, 0.4)
            
            # Availability bonus
            availability_mapping = {"high": 1.0, "medium": 0.8, "low": 0.6}
            availability_score = availability_mapping.get(option.shape.availability_tier, 0.6)
            
            # Combine scores based on priority
            if priority == "cost":
                total_score = 0.5 * cost_score + 0.3 * memory_score + 0.1 * perf_score + 0.1 * availability_score
            elif priority == "performance":
                total_score = 0.5 * perf_score + 0.2 * memory_score + 0.2 * availability_score + 0.1 * cost_score
            else:  # balanced
                total_score = 0.3 * memory_score + 0.25 * cost_score + 0.25 * perf_score + 0.2 * availability_score
            
            scored.append((option, total_score))
        
        return scored
