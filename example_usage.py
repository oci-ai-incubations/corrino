#!/usr/bin/env python3
"""
Example usage of the enhanced Model Garden functionality for GPU selection and memory calculation.

This script demonstrates how to use the new LLMMemoryCalculator and LLMGPUSelector classes
to find optimal GPU configurations for LLM deployment.
"""

import os
import sys
import django

# Setup Django environment
sys.path.append('/Users/grantneuman/workspace/corrino')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project.settings')
django.setup()

from api.models.models import LLMModel, GPUShape
from api.control_plane.model_garden import LLMMemoryCalculator, LLMGPUSelector

def main():
    print("=== LLM GPU Selection and Memory Calculation Example ===\n")
    
    # Get a model from the database (assuming data has been populated)
    try:
        model = LLMModel.objects.get(name='meta-llama/Llama-3.1-70B-Instruct')
        print(f"Selected model: {model}")
        print(f"Parameters: {model.num_param_in_billions}B")
        print(f"Architecture: {model.num_hidden_layers} layers, {model.num_attention_heads} heads")
        print(f"Precision: {model.precision.code}\n")
    except LLMModel.DoesNotExist:
        print("Error: Model not found. Please run 'python manage.py populate_model_garden_data' first.")
        return
    
    # Configuration for inference workload
    sequence_length = 2048
    batch_size = 8
    
    print(f"Workload configuration:")
    print(f"  Sequence length: {sequence_length} tokens")
    print(f"  Batch size: {batch_size}")
    print()
    
    # Calculate memory requirements using the new memory calculator
    model_size_gb = (model.num_param_in_billions * 1e9 * model.precision.bytes_per_parameter) / (1024**3)
    
    memory_breakdown = LLMMemoryCalculator.calculate_total_memory(
        model_size_gb=model_size_gb,
        num_layers=model.num_hidden_layers,
        num_kv_heads=model.num_key_value_heads,
        num_attention_heads=model.num_attention_heads,
        head_dim=model.head_dim,
        hidden_size=model.hidden_size,
        intermediate_size=model.intermediate_size,
        sequence_length=sequence_length,
        batch_size=batch_size
    )
    
    print("=== Memory Requirements Breakdown ===")
    for component, memory in memory_breakdown.items():
        print(f"  {component.replace('_', ' ').title()}: {memory:.1f} GB")
    print()
    
    # Select GPU configurations using the new GPU selector
    selector = LLMGPUSelector()
    
    # Try different optimization priorities
    priorities = ["cost", "performance", "balanced"]
    
    for priority in priorities:
        print(f"=== GPU Recommendations (Priority: {priority.title()}) ===")
        
        options = selector.select_gpu_configurations(
            total_memory_gb=memory_breakdown["total"],
            cost_priority=priority,
            availability_requirements="medium",
            max_nodes=2
        )
        
        if not options:
            print("  No viable options found.\n")
            continue
            
        # Show top 3 options
        for i, (option, score) in enumerate(options[:3]):
            print(f"  {i+1}. {option.shape.name}")
            print(f"     Strategy: {option.strategy}")
            print(f"     Parallelism: {option.tensor_parallel_size}×{option.pipeline_parallel_size} (T×P)")
            print(f"     Memory utilization: {option.memory_utilization:.1%}")
            print(f"     Cost: ${option.estimated_cost_per_hour:.1f}/hour")
            print(f"     Performance tier: {option.performance_tier}")
            print(f"     Performance score: {option.shape.performance_score} (calculated)")
            print(f"     GPU specs: {option.shape.vram_gb}GB, {option.shape.memory_bandwidth_gbps}GB/s, {option.shape.compute_tflops}TFLOPS")
            print(f"     Availability: {option.shape.availability_tier}")
            print(f"     Score: {score:.2f}")
            print(f"     Reasoning: {option.reasoning}")
            if i < 2:  # Don't add newline after last option
                print()
        print()
    
    # Show some statistics about available GPU shapes
    total_shapes = GPUShape.objects.count()
    nvlink_shapes = GPUShape.objects.filter(has_nvlink=True).count()
    mig_capable_shapes = GPUShape.objects.filter(supports_mig=True).count()
    
    print("=== Available GPU Inventory ===")
    print(f"  Total GPU shapes: {total_shapes}")
    print(f"  NVLink-enabled shapes: {nvlink_shapes}")
    print(f"  MIG-capable shapes: {mig_capable_shapes}")
    print()
    
    print("=== GPU Shapes by Performance Tier ===")
    # Count shapes by performance tier using the performance_score field
    premium_count = GPUShape.objects.filter(performance_score__gte=4.0).count()
    high_count = GPUShape.objects.filter(performance_score__gte=3.0, performance_score__lt=4.0).count()
    good_count = GPUShape.objects.filter(performance_score__gte=2.0, performance_score__lt=3.0).count()
    basic_count = GPUShape.objects.filter(performance_score__lt=2.0).count()
    
    print(f"  Premium (≥4.0): {premium_count} shapes")
    print(f"  High (3.0-3.99): {high_count} shapes")
    print(f"  Good (2.0-2.99): {good_count} shapes")
    print(f"  Basic (<2.0): {basic_count} shapes")
    print()
    
    print("=== GPU Shapes by Availability Tier ===")
    for tier in ['high', 'medium', 'low']:
        count = GPUShape.objects.filter(availability_tier=tier).count()
        print(f"  {tier.title()} availability: {count} shapes")
    
    print("\n=== Example Complete ===")

if __name__ == "__main__":
    main()