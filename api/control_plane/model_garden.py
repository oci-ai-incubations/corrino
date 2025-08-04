import logging
import math
from typing import List, Dict, Optional, Tuple

from api.models.models import LLMModel, GPUShape, DeploymentOption, InterconnectType, DeploymentStrategy
from api.control_plane.compute import ComputeInterface

logger = logging.getLogger('control')


class LLMMemoryCalculator:
    """Calculate memory requirements for LLM inference"""
    
    @staticmethod
    def get_framework_overhead_estimate_in_gb():
        pytorch_cuda_runtime = 1
        model_metadata_computational_graph = 0.5
        memory_fragmentation_buffer = 1
        inference_engine_overhead = 0.8
        return pytorch_cuda_runtime + model_metadata_computational_graph + memory_fragmentation_buffer + inference_engine_overhead

    @staticmethod
    def compute_model_size(model: LLMModel, sequence_length: int, batch_size: int):
        """"
        Compute the memory requirements for a model.
        Args:
            model: LLMModel (LLMModel object)
            sequence_length: int (number of tokens in a sequence at inference time)
            batch_size: int (number of tokens in a batch at inference time)
        Returns:
            int: memory requirements in GB
        """
        kv_cache_memory_requirements_in_gb = LLMMemoryCalculator.calculate_kv_cache_memory(
            num_layers=model.num_hidden_layers,
            num_kv_heads=model.num_key_value_heads,
            head_dim=model.head_dim,
            sequence_length=sequence_length,
            batch_size=batch_size,
            precision_bytes=model.precision.bytes_per_parameter
        )
        base_model_memory_requirements_in_gb = model.num_param_in_billions * 1_000_000_000 * model.precision.bytes_per_parameter / (1024 * 1024 * 1024)
        activation_memory_requirements_in_gb = LLMMemoryCalculator.calculate_activation_memory(
            num_attention_heads=model.num_attention_heads,
            sequence_length=sequence_length,
            batch_size=batch_size,
            hidden_size=model.hidden_size,
            intermediate_size=model.intermediate_size,
            precision_bytes=model.precision.bytes_per_parameter
        )
        framework_overhead_estimate_in_gb = LLMMemoryCalculator.get_framework_overhead_estimate_in_gb()
        memory_requirements = base_model_memory_requirements_in_gb + kv_cache_memory_requirements_in_gb + activation_memory_requirements_in_gb + framework_overhead_estimate_in_gb
        memory_requirements_with_safety_margin = memory_requirements * 1.2
        return memory_requirements_with_safety_margin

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


class GPUAvailabilityAnalyzer:
    """Analyzes real-time GPU quota and capacity data to determine availability"""
    
    @staticmethod
    def analyze_shape_availability(quota_capacity_data: List[Dict], target_shape_name: str) -> Dict:
        """
        Analyze availability for a specific GPU shape based on real-time OCI data
        
        Args:
            quota_capacity_data: Output from ComputeInterface.get_quota_and_capacity_for_gpu_shapes()
            target_shape_name: Name of the GPU shape to analyze
            
        Returns:
            Dict with availability analysis including scores and reasoning
        """
        # Find the shape data
        shape_data = None
        for entry in quota_capacity_data:
            if entry['shape'] == target_shape_name:
                shape_data = entry
                break
        
        if not shape_data:
            return {
                'available': False,
                'score': 0.0,
                'reasoning': f"Shape {target_shape_name} not found in capacity data",
                'capacity_status': 'unknown',
                'quota_status': 'unknown',
                'total_capacity': 0,
                'usable_quota': 0
            }
        
        # Analyze capacity
        capacity_data = shape_data.get('capacity', {})
        total_capacity = capacity_data.get('total', 0)
        capacity_reasoning = []
        
        if total_capacity == 0:
            capacity_status = 'none'
            capacity_reasoning.append("No capacity available")
        else:
            # Check availability domains
            available_ads = []
            for ad_info in capacity_data.get('where', []):
                if ad_info.get('availability_status') == 'AVAILABLE' and ad_info.get('count', 0) > 0:
                    available_ads.append(ad_info)
            
            if not available_ads:
                capacity_status = 'unavailable'
                capacity_reasoning.append("No available capacity in any availability domain")
            elif len(available_ads) == len(capacity_data.get('where', [])):
                capacity_status = 'excellent'
                capacity_reasoning.append(f"Available in all {len(available_ads)} availability domains")
            else:
                capacity_status = 'limited'
                capacity_reasoning.append(f"Available in {len(available_ads)} of {len(capacity_data.get('where', []))} availability domains")
        
        # Analyze quota
        quota_data = shape_data.get('quotas', [])
        total_usable_quota = 0
        quota_reasoning = []
        
        if not quota_data or (len(quota_data) == 1 and isinstance(quota_data[0], dict) and quota_data[0].get('error_message')):
            quota_status = 'unknown'
            quota_reasoning.append("Quota information not available")
        else:
            # Calculate total usable quota across all availability domains
            for quota_group in quota_data:
                if isinstance(quota_group, list):
                    for quota_limit in quota_group:
                        ad_availabilities = quota_limit.get('ad_availabilities', [])
                        for ad_quota in ad_availabilities:
                            remaining = ad_quota.get('remaining_quota', 0)
                            total_usable_quota += remaining
            
            if total_usable_quota == 0:
                quota_status = 'none'
                quota_reasoning.append("No remaining quota available")
            elif total_usable_quota < 4:  # Low threshold
                quota_status = 'low'
                quota_reasoning.append(f"Limited quota: {total_usable_quota} GPUs remaining")
            elif total_usable_quota < 16:  # Medium threshold
                quota_status = 'medium'
                quota_reasoning.append(f"Moderate quota: {total_usable_quota} GPUs remaining")
            else:
                quota_status = 'high'
                quota_reasoning.append(f"Ample quota: {total_usable_quota} GPUs remaining")
        
        # Calculate overall availability score (0.0 to 1.0)
        capacity_scores = {
            'none': 0.0,
            'unavailable': 0.0,
            'limited': 0.6,
            'excellent': 1.0,
            'unknown': 0.3
        }
        
        quota_scores = {
            'none': 0.0,
            'low': 0.4,
            'medium': 0.7,
            'high': 1.0,
            'unknown': 0.5
        }
        
        capacity_score = capacity_scores.get(capacity_status, 0.0)
        quota_score = quota_scores.get(quota_status, 0.0)
        
        # Overall score is the minimum of capacity and quota (bottleneck principle)
        overall_score = min(capacity_score, quota_score)
        
        # Shape is considered available if both capacity and quota allow usage
        available = capacity_score > 0 and quota_score > 0
        
        # Combine reasoning
        reasoning_parts = []
        if capacity_reasoning:
            reasoning_parts.extend(capacity_reasoning)
        if quota_reasoning:
            reasoning_parts.extend(quota_reasoning)
        
        reasoning = "; ".join(reasoning_parts) if reasoning_parts else "No availability constraints"
        
        return {
            'available': available,
            'score': overall_score,
            'reasoning': reasoning,
            'capacity_status': capacity_status,
            'quota_status': quota_status,
            'total_capacity': total_capacity,
            'usable_quota': total_usable_quota
        }
    
    @staticmethod
    def get_availability_data_for_shapes(shape_names: List[str]) -> Dict[str, Dict]:
        """
        Get availability analysis for multiple GPU shapes
        
        Args:
            shape_names: List of GPU shape names to analyze
            
        Returns:
            Dict mapping shape names to availability analysis
        """
        try:
            # Get real-time quota and capacity data
            quota_capacity_data = ComputeInterface.get_quota_and_capacity_for_gpu_shapes()
            
            # Analyze each requested shape
            availability_data = {}
            for shape_name in shape_names:
                availability_data[shape_name] = GPUAvailabilityAnalyzer.analyze_shape_availability(
                    quota_capacity_data, shape_name
                )
            
            return availability_data
            
        except Exception as e:
            logger.error(f"Error getting availability data: {e}")
            # Return fallback data indicating unknown availability
            return {
                shape_name: {
                    'available': True,  # Assume available to not block selections
                    'score': 0.5,
                    'reasoning': f"Could not determine availability: {str(e)}",
                    'capacity_status': 'unknown',
                    'quota_status': 'unknown',
                    'total_capacity': 0,
                    'usable_quota': 0
                }
                for shape_name in shape_names
            }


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
        min_availability_score: float = 0.0  # Minimum availability score (0.0 to 1.0)
    ) -> List[Tuple[Dict, float]]:
        """
        Select optimal GPU configurations for LLM deployment
        
        Args:
            total_memory_gb: Total memory requirement for the model
            cost_priority: Optimization priority
            max_nodes: Maximum number of nodes to consider
            exclude_shapes: Shape names to exclude
            min_availability_score: Minimum availability score (0.0 to 1.0)
        
        Returns:
            List of viable deployment options, sorted by suitability
        """
        exclude_shapes = exclude_shapes or []
        viable_options = []
        
        # Get real-time availability data for all shapes
        shape_names = [shape.name for shape in self.shapes if shape.name not in exclude_shapes]
        availability_data = GPUAvailabilityAnalyzer.get_availability_data_for_shapes(shape_names)
        
        # Filter shapes by availability
        available_shapes = []
        excluded_shapes = {}  # Track why shapes were excluded
        
        for shape in self.shapes:
            if shape.name in exclude_shapes:
                excluded_shapes[shape.name] = "Explicitly excluded"
                continue
                
            availability = availability_data.get(shape.name, {})
            availability_score = availability.get('score', 0.0)
            
            if availability_score < min_availability_score:
                excluded_shapes[shape.name] = availability.get('reasoning', 'Low availability score')
                continue
                
            available_shapes.append(shape)
        
        # Store availability data for scoring later
        self.availability_data = availability_data
        self.excluded_shapes = excluded_shapes
        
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
        sorted_options = sorted(scored_options, key=lambda x: x[1], reverse=True)
        
        # Return both the options and excluded shapes information
        return {
            'options': sorted_options,
            'excluded_shapes': self.excluded_shapes,
            'availability_summary': {
                shape_name: {
                    'score': avail_data.get('score', 0.0),
                    'reasoning': avail_data.get('reasoning', 'Unknown'),
                    'capacity_status': avail_data.get('capacity_status', 'unknown'),
                    'quota_status': avail_data.get('quota_status', 'unknown')
                }
                for shape_name, avail_data in self.availability_data.items()
            }
        }
    

    
    def _get_mig_options(self, shapes: List[GPUShape], memory_gb: float) -> List[Dict]:
        """Get MIG deployment options"""
        options = []
        for shape in shapes:
            if shape.supports_mig and shape.vram_gb >= memory_gb:
                utilization = memory_gb / shape.vram_gb
                
                # Calculate fractional cost (assuming MIG allows sharing)
                fraction_used = max(0.125, memory_gb / shape.vram_gb)  # Min 1/8 slice
                fractional_cost = shape.estimated_cost_per_hour * fraction_used
                
                options.append({
                    'shape': shape,
                    'strategy': "mig",
                    'tensor_parallel_size': 1,
                    'pipeline_parallel_size': 1,
                    'memory_utilization': utilization,
                    'estimated_cost_per_hour': fractional_cost,
                    'performance_tier': "good",
                    'reasoning': f"MIG slice using {fraction_used:.2f} of GPU capacity",
                    'nodes_required': 1
                })
        return options
    
    def _get_single_gpu_options(self, shapes: List[GPUShape], memory_gb: float) -> List[Dict]:
        """Get single GPU deployment options"""
        options = []
        for shape in shapes:
            if shape.gpus_per_node == 1 and shape.vram_gb >= memory_gb:
                utilization = memory_gb / shape.vram_gb
                
                # Skip if utilization is too low (wasteful) unless no other options
                if utilization < 0.3:
                    continue
                
                options.append({
                    'shape': shape,
                    'strategy': "single_gpu",
                    'tensor_parallel_size': 1,
                    'pipeline_parallel_size': 1,
                    'memory_utilization': utilization,
                    'estimated_cost_per_hour': shape.estimated_cost_per_hour,
                    'performance_tier': self._get_performance_tier(shape),
                    'reasoning': "Single GPU deployment - no parallelism needed",
                    'nodes_required': 1
                })
        return options
    
    def _get_single_node_options(self, shapes: List[GPUShape], memory_gb: float) -> List[Dict]:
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
                
                options.append({
                    'shape': shape,
                    'strategy': strategy,
                    'tensor_parallel_size': tensor_parallel,
                    'pipeline_parallel_size': pipeline_parallel,
                    'memory_utilization': utilization,
                    'estimated_cost_per_hour': shape.estimated_cost_per_hour,
                    'performance_tier': self._get_performance_tier(shape),
                    'reasoning': reasoning,
                    'nodes_required': 1
                })
        return options
    
    def _get_multi_node_options(self, shapes: List[GPUShape], memory_gb: float, max_nodes: int) -> List[Dict]:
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
                    
                    options.append({
                        'shape': shape,
                        'strategy': "hybrid_parallel",
                        'tensor_parallel_size': shape.gpus_per_node,
                        'pipeline_parallel_size': num_nodes,
                        'memory_utilization': utilization,
                        'estimated_cost_per_hour': shape.estimated_cost_per_hour * num_nodes,
                        'performance_tier': self._get_performance_tier(shape),
                        'reasoning': f"Hybrid parallelism: {shape.gpus_per_node} tensor × {num_nodes} pipeline",
                        'nodes_required': num_nodes
                    })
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
    
    def _score_options(self, options: List[Dict], priority: str) -> List[Tuple[Dict, float]]:
        """Score deployment options based on priority"""
        scored = []
        
        for option in options:
            # Memory efficiency score (0-1)
            if option['memory_utilization'] > 0.9:
                memory_score = 0.5  # Too tight
            elif option['memory_utilization'] > 0.7:
                memory_score = 1.0  # Optimal
            elif option['memory_utilization'] > 0.5:
                memory_score = 0.8  # Good
            else:
                memory_score = 0.4  # Wasteful
            
            # Cost efficiency score (0-1)
            cost_score = 1.0 / (1.0 + option['estimated_cost_per_hour'] / 10.0)
            
            # Performance score (0-1)
            perf_mapping = {"premium": 1.0, "high": 0.8, "good": 0.6, "basic": 0.4}
            perf_score = perf_mapping.get(option['performance_tier'], 0.4)
            
            # Real-time availability score
            shape_availability = self.availability_data.get(option['shape'].name, {})
            availability_score = shape_availability.get('score', 0.5)
            
            # Add availability reasoning to option
            availability_reasoning = shape_availability.get('reasoning', 'Availability status unknown')
            if 'availability_reasoning' not in option:
                option['availability_reasoning'] = availability_reasoning
                option['capacity_status'] = shape_availability.get('capacity_status', 'unknown')
                option['quota_status'] = shape_availability.get('quota_status', 'unknown')
            
            # Combine scores based on priority
            if priority == "cost":
                total_score = 0.5 * cost_score + 0.3 * memory_score + 0.1 * perf_score + 0.1 * availability_score
            elif priority == "performance":
                total_score = 0.5 * perf_score + 0.2 * memory_score + 0.2 * availability_score + 0.1 * cost_score
            else:  # balanced
                total_score = 0.3 * memory_score + 0.25 * cost_score + 0.25 * perf_score + 0.2 * availability_score
            
            scored.append((option, total_score))
        
        return scored
