# api/models/lookups.py
from django.db import models

class Precision(models.Model):
    """
    bf16, fp16, fp8, int8, int4 … (weights dtype).
    """
    code = models.CharField(max_length=8, unique=True)
    bytes_per_parameter = models.IntegerField()

    def __str__(self):
        return self.code

class CheckpointFormat(models.Model):
    """
    safetensors, gguf, trt_plan, etc.
    """
    code = models.CharField(max_length=16, unique=True)

    def __str__(self):
        return self.code

class GPUArch(models.Model):
    """
    High-level GPU architecture - used to match engines & shapes.
    """
    code = models.CharField(max_length=16, unique=True)  # e.g. SM80, SM90, MI300X
    vendor = models.CharField(max_length=16)             # NVIDIA / AMD / Intel

    def __str__(self):
        return f"{self.code} ({self.vendor})"

class LLMFamily(models.Model):
    """
    Broad architectural family (llama, mistral, falcon …)
    """
    name = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.name

class InterconnectType(models.Model):
    """
    GPU interconnect types (none, pcie, nvlink, infinity_fabric)
    """
    code = models.CharField(max_length=16, unique=True)
    bandwidth_gbps = models.IntegerField(null=True, blank=True, help_text="Bandwidth in Gbps")
    
    def __str__(self):
        return self.code

class DeploymentStrategy(models.Model):
    """
    Available deployment strategies for LLM inference
    """
    code = models.CharField(max_length=32, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.code
