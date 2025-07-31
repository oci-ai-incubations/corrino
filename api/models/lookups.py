# api/models/lookups.py
from django.db import models

class Precision(models.Model):
    """
    bf16, fp16, fp8, int8, int4 … (weights dtype).
    """
    code = models.CharField(max_length=8, unique=True)

class CheckpointFormat(models.Model):
    """
    safetensors, gguf, trt_plan, etc.
    """
    code = models.CharField(max_length=16, unique=True)

class GPUArch(models.Model):
    """
    High-level GPU architecture - used to match engines & shapes.
    """
    code = models.CharField(max_length=16, unique=True)  # e.g. SM80, SM90, MI300X
    vendor = models.CharField(max_length=16)             # NVIDIA / AMD / Intel

class LLMFamily(models.Model):
    """
    Broad architectural family (llama, mistral, falcon …)
    """
    name = models.CharField(max_length=32, unique=True)
