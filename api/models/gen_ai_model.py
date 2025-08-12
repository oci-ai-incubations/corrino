from django.db import models
from django.utils import timezone
from rest_framework import serializers
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from utils import performance


class Precision(models.Model):
    """
    bf16, fp16, fp8, int8, int4 … (weights dtype).
    """
    code = models.CharField(max_length=8, unique=True)
    bytes_per_parameter = models.IntegerField()

    def __str__(self):
        return self.code
    
class PrecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Precision
        fields = ['id', 'code', 'bytes_per_parameter']


class ModelFamily(models.Model):
    """
    Broad architectural family (llama, mistral, falcon …)
    """
    name = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.name
    
class ModelFamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelFamily
        fields = ['id', 'name']
    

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
    

class GenAIModelDatabaseSerializer(serializers.ModelSerializer):
    """
    Serializer for LLMModel
    """
    family = ModelFamilySerializer(read_only=True)
    family_id = serializers.PrimaryKeyRelatedField(
        queryset=ModelFamily.objects.all(),
        write_only=True,
        help_text="ID of the LLM family"
    )
    precision = PrecisionSerializer(read_only=True)
    precision_id = serializers.PrimaryKeyRelatedField(
        queryset=Precision.objects.all(),
        write_only=True,
        help_text="Select precision"
    )

    class Meta:
        model = GenAIModel
        fields = [
            'id', 'name', 'family', 'family_id', 'num_param_in_billions', 'num_hidden_layers',
            'num_attention_heads', 'num_key_value_heads', 'intermediate_size', 'hidden_size',
            'head_dim', 'precision', 'precision_id'
        ]

    def create(self, validated_data):
        # Extract the foreign key data
        family = validated_data.pop('family_id')
        precision = validated_data.pop('precision_id')

        # Set the foreign keys
        validated_data['family'] = family
        validated_data['precision'] = precision

        # Create the GenAIModel instance
        gen_ai_model = GenAIModel.objects.create(**validated_data)

        return gen_ai_model

    def update(self, instance, validated_data):
        # Extract the foreign key data
        family = validated_data.pop('family_id', None)
        precision = validated_data.pop('precision_id', None)

        # Update simple fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Update foreign keys if provided
        if family is not None:
            instance.family = family
        if precision is not None:
            instance.precision = precision

        instance.save()

        return instance

class GenAIModelDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting LLMModel data.
    """
    queryset = GenAIModel.objects.all()
    serializer_class = GenAIModelDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)