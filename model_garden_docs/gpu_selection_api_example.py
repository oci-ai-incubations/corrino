#!/usr/bin/env python3
"""
Example usage of the new GPU Selection API endpoint.

This demonstrates how to call the POST /llm_models_database/gpu-selection/ endpoint
to get optimal GPU deployment configurations for LLM models.
"""

import requests
import json

# API Configuration
BASE_URL = "http://localhost:8000"  # Update with your actual API URL
API_ENDPOINT = f"{BASE_URL}/llm_models_database/gpu-selection/"

# Example 1: Get GPU recommendations for Llama 3.1 70B with balanced optimization
def example_balanced_70b():
    print("=== Example 1: Llama 3.1 70B - Balanced Optimization ===")
    
    payload = {
        "model_id": 2,  # Assuming this is the ID for Llama 3.1 70B
        "sequence_length": 2048,
        "batch_size": 8,
        "cost_priority": "balanced",
        "max_nodes": 4,
        "availability_requirements": "medium"
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer YOUR_TOKEN_HERE"  # Update with actual auth
    }
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']['name']}")
            print(f"Memory Required: {data['memory_requirements']['total']:.1f} GB")
            print(f"Found {data['total_options_found']} deployment options:")
            
            for i, option in enumerate(data['deployment_options'][:3]):  # Show top 3
                gpu = option['gpu_shape']
                config = option['deployment_config']
                print(f"\n  {i+1}. {gpu['name']}")
                print(f"     Strategy: {config['strategy']}")
                print(f"     Parallelism: {config['tensor_parallel_size']}×{config['pipeline_parallel_size']}")
                print(f"     Cost: ${config['estimated_cost_per_hour']:.1f}/hour")
                print(f"     Performance: {config['performance_tier']} (score: {gpu['performance_score']})")
                print(f"     Memory utilization: {config['memory_utilization']:.1%}")
                print(f"     Selection score: {option['selection_score']}")
                print(f"     Reasoning: {config['reasoning']}")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

# Example 2: Cost-optimized recommendations for Llama 3.1 8B
def example_cost_optimized_8b():
    print("\n=== Example 2: Llama 3.1 8B - Cost Optimization ===")
    
    payload = {
        "model_id": 1,  # Assuming this is the ID for Llama 3.1 8B
        "sequence_length": 4096,  # Longer sequences
        "batch_size": 16,         # Larger batch
        "cost_priority": "cost",  # Optimize for cost
        "max_nodes": 2,           # Limit to 2 nodes
        "availability_requirements": "high"  # Need high availability
    }
    
    headers = {
        "Content-Type": "application/json", 
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']['name']}")
            print(f"Memory Required: {data['memory_requirements']['total']:.1f} GB")
            print(f"Cost priority: {data['workload_config']['cost_priority']}")
            
            if data['deployment_options']:
                best_option = data['deployment_options'][0]
                gpu = best_option['gpu_shape']
                config = best_option['deployment_config']
                
                print(f"\nBest cost option:")
                print(f"  GPU: {gpu['name']}")
                print(f"  Cost: ${config['estimated_cost_per_hour']:.1f}/hour")
                print(f"  Memory efficiency: ${gpu['memory_per_dollar_hour']:.1f} GB per $/hour")
                print(f"  Strategy: {config['strategy']}")
            else:
                print("No viable options found!")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

# Example 3: Performance-optimized with specific GPU shape
def example_performance_specific_gpu():
    print("\n=== Example 3: Performance Optimization with Specific GPU ===")
    
    payload = {
        "model_id": 2,  # Llama 3.1 70B
        "gpu_shape_id": 10,  # Assuming this is H100 shape ID
        "sequence_length": 8192,     # Very long sequences
        "batch_size": 4,             # Smaller batch for long sequences
        "cost_priority": "performance",  # Optimize for performance
        "max_nodes": 1,              # Single node only
        "availability_requirements": "low"  # Accept lower availability for performance
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']['name']}")
            print(f"Workload: {data['workload_config']['sequence_length']} tokens, batch {data['workload_config']['batch_size']}")
            
            print("\nMemory breakdown:")
            for component, memory in data['memory_requirements'].items():
                print(f"  {component.replace('_', ' ').title()}: {memory:.1f} GB")
            
            if data['deployment_options']:
                option = data['deployment_options'][0]
                gpu = option['gpu_shape']
                config = option['deployment_config']
                
                print(f"\nRecommended configuration:")
                print(f"  GPU: {gpu['name']}")
                print(f"  Specs: {gpu['gpu_vram_gb']}GB, {gpu['per_gpu_memory_bandwidth_gbps']}GB/s, {gpu['per_gpu_compute_tflops_bf16']}TFLOPS")
                print(f"  Performance score: {gpu['performance_score']}")
                print(f"  Strategy: {config['strategy']}")
                print(f"  Parallelism: {config['tensor_parallel_size']}×{config['pipeline_parallel_size']}")
                print(f"  Memory utilization: {config['memory_utilization']:.1%}")
                print(f"  Cost: ${config['estimated_cost_per_hour']:.1f}/hour")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

# Example 4: Get memory breakdown only (using existing endpoint)
def example_memory_calculation():
    print("\n=== Example 4: Memory Calculation Only ===")
    
    payload = {
        "model_id": 3,  # Assuming this is Llama 3.1 405B
        "sequence_length": 2048,
        "batch_size": 1
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
    
    try:
        # Use the existing compute-size endpoint
        memory_endpoint = f"{BASE_URL}/llm_models_database/compute-size/"
        response = requests.post(memory_endpoint, json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model_name']}")
            print(f"Parameters: {data['model_id']}")
            print(f"Workload: {data['sequence_length']} tokens, batch {data['batch_size']}")
            print(f"Total memory required: {data['model_size_gb']} GB")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    print("GPU Selection API Examples")
    print("=" * 50)
    print("\nNOTE: Update BASE_URL and authentication before running!")
    print("Ensure your database is populated with model and GPU shape data.\n")
    
    # Run examples (commented out to avoid actual API calls)
    # example_balanced_70b()
    # example_cost_optimized_8b() 
    # example_performance_specific_gpu()
    # example_memory_calculation()
    
    print("\nAPI Endpoint Documentation:")
    print(f"POST {API_ENDPOINT}")
    print("\nRequired parameters:")
    print("  - model_id: int (ID of LLM model)")
    print("\nOptional parameters:")
    print("  - gpu_shape_id: int (filter to specific GPU shape)")
    print("  - sequence_length: int (default: 2048)")
    print("  - batch_size: int (default: 8)")
    print("  - cost_priority: 'cost'|'performance'|'balanced' (default: 'balanced')")
    print("  - max_nodes: int (default: 4)")
    print("  - availability_requirements: 'high'|'medium'|'low' (default: 'medium')")
    
    print("\nResponse includes:")
    print("  - model: Model information")
    print("  - workload_config: Workload parameters used")
    print("  - memory_requirements: Detailed memory breakdown") 
    print("  - deployment_options: Ranked list of GPU configurations")
    print("  - total_options_found: Number of viable options")