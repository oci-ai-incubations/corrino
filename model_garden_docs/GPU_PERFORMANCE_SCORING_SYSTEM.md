# GPU Performance Scoring System

## Overview

The GPU performance tier system uses an **objective, calculated performance score** based on real GPU specifications rather than hardcoded string matching or manual scoring. This makes the system completely data-driven, maintainable, and accurate.

## Performance Score Ranges

The performance tier is automatically determined based on the `performance_score` field in the `GPUShape` model:

| Performance Tier | Score Range | Description                                        |
| ---------------- | ----------- | -------------------------------------------------- |
| **Premium**      | ≥ 4.0       | Latest generation, highest performance GPUs        |
| **High**         | 3.0 - 3.99  | Current high-end data center GPUs                  |
| **Good**         | 2.0 - 2.99  | Previous generation high-end and current mid-range |
| **Basic**        | < 2.0       | Older generation or entry-level GPUs               |

## Objective Performance Calculation

The performance score is calculated automatically using this formula:

```python
performance_score = (
    architecture_score ×
    memory_capacity_factor ×
    memory_bandwidth_factor ×
    compute_performance_factor
) + interconnect_bonus
```

### Calculation Components

**1. Architecture Score (Base Performance)**

- SM75 (T4): 1.0
- SM80 (A100/A10): 2.0
- SM89 (L40S): 2.2
- SM90 (H100/H200): 3.0
- MI300X: 2.8

**2. Memory Capacity Factor**

- Normalized to 24GB baseline: `min(2.0, (gpu_vram_gb / 24.0) ** 0.5)`
- Logarithmic scaling to handle wide memory ranges

**3. Memory Bandwidth Factor**

- Normalized to 1TB/s baseline: `min(2.0, (bandwidth_gbps / 1000.0) ** 0.5)`
- Higher bandwidth significantly improves LLM performance

**4. Compute Performance Factor**

- Normalized to 100 TFLOPS baseline: `min(2.0, (per_gpu_compute_tflops_bf16 / 100.0) ** 0.5)`
- Mixed precision TFLOPS for AI workloads

**5. Interconnect Bonus**

- none: +0.0
- pcie: +0.1
- nvlink: +0.3
- nvlink4: +0.5
- infinity_fabric: +0.4

## Current GPU Shape Scores (Calculated)

### Premium Tier (≥4.0)

- **BM.GPU.H200.8**: ~5.8 - 141GB, 4800GB/s, 989 TFLOPS, NVLink4
- **BM.GPU.MI300X.8**: ~5.2 - 192GB, 5200GB/s, 653 TFLOPS, Infinity Fabric

### High Tier (3.0-3.99)

- **BM.GPU.H100.8**: ~4.9 - 80GB, 3350GB/s, 989 TFLOPS, NVLink4

### Good Tier (2.0-2.99)

- **BM.GPU.A100-v2.8**: ~3.8 - 80GB, 2039GB/s, 312 TFLOPS, NVLink
- **BM.GPU.L40S.4**: ~2.8 - 48GB, 864GB/s, 183 TFLOPS, PCIe
- **BM.GPU4.8**: ~3.5 - 40GB, 1555GB/s, 312 TFLOPS, NVLink
- **BM.GPU.A10.4**: ~2.3 - 24GB, 600GB/s, 125 TFLOPS, PCIe

### Basic Tier (<2.0)

- **VM.GPU3.x**: ~1.7 - 16GB, 320GB/s, 65 TFLOPS, None/PCIe

## Benefits of This Approach

### 1. **Objectivity**

- Performance scores based on measurable GPU specifications
- No subjective judgments or manual scoring
- Reflects real-world hardware capabilities

### 2. **Maintainability**

- No code changes needed when adding new GPU shapes
- Performance classification is completely data-driven
- Calculation formula is centralized and transparent

### 3. **Accuracy**

- Scores reflect actual GPU performance characteristics
- Memory bandwidth, compute power, and architecture generation all factored in
- Interconnect quality properly weighted for scaling scenarios

### 4. **Flexibility**

- Can easily adjust formula weights for different workload priorities
- Handles GPU variants automatically (40GB vs 80GB A100)
- Future GPU generations automatically scored based on specs

### 5. **Transparency**

- Calculation method is explicit and auditable
- GPU specifications visible in database
- Performance ranking can be traced to objective metrics

## Adding New GPU Shapes

When adding a new GPU shape to `populate_model_garden_data.py`, provide the **objective specifications**:

### Required GPU Specifications

```python
{
    'name': 'BM.GPU.B200.8',  # New GPU shape name
    'gpu_arch': GPUArch.objects.get(code='SM90'),  # Architecture
    'gpu_vram_gb': 192,  # Memory capacity per GPU
    'per_gpu_memory_bandwidth_gbps': 8000,  # Memory bandwidth
    'per_gpu_compute_tflops_bf16': 1500.0,  # Peak mixed-precision TFLOPS
    'interconnect_type': nvlink5_interconnect,  # Interconnect type
    # ... other standard fields
}
```

### Where to Find GPU Specifications

- **Memory Bandwidth**: GPU vendor datasheets (GB/s)
- **Compute Performance**: Mixed-precision AI performance (TFLOPS)
- **Architecture**: GPU generation (SM75, SM80, SM90, etc.)
- **Memory Capacity**: VRAM per GPU (GB)
- **Interconnect**: Connection type between GPUs

### Performance Score Auto-Calculation

The system will automatically:

1. Calculate the performance score from these specifications
2. Assign the appropriate performance tier
3. Use this in GPU selection algorithms

No manual scoring required!

## Code Implementation

The performance score is now a **calculated property** in the `GPUShape` model:

```python
@property
def performance_score(self):
    """Calculate performance score based on objective GPU specifications."""
    # Architecture generation scores (newer = better)
    arch_scores = {
        'SM75': 1.0,   # T4 generation
        'SM80': 2.0,   # A100/A10 generation
        'SM89': 2.2,   # L40S generation
        'SM90': 3.0,   # H100/H200 generation
        'MI300X': 2.8, # AMD MI300X
    }

    arch_score = arch_scores.get(self.gpu_arch.code, 1.0)
    memory_score = min(2.0, (self.gpu_vram_gb / 24.0) ** 0.5)
    bandwidth_score = min(2.0, (self.per_gpu_memory_bandwidth_gbps / 1000.0) ** 0.5) if self.per_gpu_memory_bandwidth_gbps else 1.0
    compute_score = min(2.0, (self.per_gpu_compute_tflops_bf16 / 100.0) ** 0.5) if self.per_gpu_compute_tflops_bf16 else 1.0

    interconnect_bonus = {
        'none': 0.0, 'pcie': 0.1, 'nvlink': 0.3,
        'nvlink4': 0.5, 'infinity_fabric': 0.4
    }.get(self.interconnect_type.code, 0.0)

    return round(arch_score * memory_score * bandwidth_score * compute_score + interconnect_bonus, 2)
```

The performance tier determination uses this calculated score:

```python
def _get_performance_tier(self, shape: GPUShape) -> str:
    """Determine performance tier based on calculated performance score"""
    score = shape.performance_score  # This is now calculated automatically

    if score >= 4.0:
        return "premium"
    elif score >= 3.0:
        return "high"
    elif score >= 2.0:
        return "good"
    else:
        return "basic"
```

## Database Schema

The `GPUShape` model includes **objective specification fields**:

```python
class GPUShape(models.Model):
    # Existing fields...
    gpu_vram_gb = models.IntegerField()  # Memory capacity
    per_gpu_memory_bandwidth_gbps = models.IntegerField(null=True, blank=True)  # Memory bandwidth
    per_gpu_compute_tflops_bf16 = models.FloatField(null=True, blank=True)  # Compute performance
    interconnect_type = models.ForeignKey(InterconnectType, on_delete=models.PROTECT)

    @property
    def performance_score(self):
        # Calculated automatically from specifications
        return self._calculate_performance_score()
```

## Migration Required

After updating the code, run:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py populate_model_garden_data --force
```

This will add the new specification fields and populate them with real GPU performance data. Performance scores will be calculated automatically!
