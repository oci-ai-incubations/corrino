from django.db import models
from django.utils import timezone

class Precision(models.Model):
    """
    bf16, fp16, fp8, int8, int4 … (weights dtype).
    """
    code = models.CharField(max_length=8, unique=True)
    bytes_per_parameter = models.IntegerField()

    def __str__(self):
        return self.code


class ModelFamily(models.Model):
    """
    Broad architectural family (llama, mistral, falcon …)
    """
    name = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.name
    

class GenAIModel(models.Model):
    """
    Kubernetes Manifest File Archive
    """

    name             = models.CharField(max_length=128, unique=True)
    family           = models.ForeignKey(ModelFamily, on_delete=models.PROTECT)
    num_param_in_billions         = models.FloatField(help_text="Billions of parameters")
    num_hidden_layers      = models.IntegerField(help_text="Number of hidden layers")
    num_attention_heads     = models.IntegerField(help_text="Number of attention heads")
    num_key_value_heads     = models.IntegerField(help_text="Number of key-value heads")
    intermediate_size       = models.IntegerField(help_text="Intermediate size")
    hidden_size             = models.IntegerField(help_text="Hidden size")
    head_dim                = models.IntegerField(help_text="Head dimension")
    precision = models.ForeignKey(Precision, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.name} ({self.num_param_in_billions}B)"