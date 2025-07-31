import json
import logging

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.compute import ComputeInterface
from api.models.models import LLMModel, InferenceEngine, GPUShape
from api.models.lookups import Precision, CheckpointFormat, GPUArch, LLMFamily
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils import performance

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# SERIALIZERS
# ----------------------------------------------------------------------------------------

class LLMFamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = LLMFamily
        fields = ['id', 'name']

class PrecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Precision
        fields = ['id', 'code']

class CheckpointFormatSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckpointFormat
        fields = ['id', 'code']

class GPUArchSerializer(serializers.ModelSerializer):
    class Meta:
        model = GPUArch
        fields = ['id', 'code', 'vendor']

class InferenceEngineDatabaseSerializer(serializers.ModelSerializer):
    """
    Serializer for InferenceEngine
    """
    supported_families = LLMFamilySerializer(many=True, read_only=True)
    supported_precisions = PrecisionSerializer(many=True, read_only=True)
    supported_chk_formats = CheckpointFormatSerializer(many=True, read_only=True)
    supported_gpu_arches = GPUArchSerializer(many=True, read_only=True)

    class Meta:
        model = InferenceEngine
        fields = [
            'id', 'name', 'version', 'supported_families', 'supported_precisions',
            'supported_chk_formats', 'supported_gpu_arches', 'tp_support', 'pp_support',
            'multinode_tp_support', 'needs_nvlink_for_tp', 'needs_rdma_for_xnode',
            'container_image', 'docs_url'
        ]

class GPUShapeDatabaseSerializer(serializers.ModelSerializer):
    """
    Serializer for GPUShape
    """
    gpu_arch = GPUArchSerializer(read_only=True)

    class Meta:
        model = GPUShape
        fields = [
            'id', 'name', 'gpu_arch', 'vram_gb', 'gpus_per_node',
            'nvlink', 'rdma', 'region', 'local_nvme_gb'
        ]

class LLMModelDatabaseSerializer(serializers.ModelSerializer):
    """
    Serializer for LLMModel
    """
    family = LLMFamilySerializer(read_only=True)
    family_id = serializers.PrimaryKeyRelatedField(
        queryset=LLMFamily.objects.all(),
        write_only=True,
        help_text="ID of the LLM family"
    )
    checkpoint_formats = CheckpointFormatSerializer(many=True, read_only=True)
    checkpoint_format_ids = serializers.PrimaryKeyRelatedField(
        queryset=CheckpointFormat.objects.all(),
        many=True,
        write_only=True,
        help_text="Select checkpoint formats"
    )
    available_precisions = PrecisionSerializer(many=True, read_only=True)
    available_precision_ids = serializers.PrimaryKeyRelatedField(
        queryset=Precision.objects.all(),
        many=True,
        write_only=True,
        help_text="Select available precisions"
    )

    class Meta:
        model = LLMModel
        fields = [
            'id', 'name', 'family', 'family_id', 'num_param_in_billions', 'num_hidden_layers',
            'num_attention_heads', 'num_key_value_heads', 'hidden_size', 'head_dim',
            'max_position_embeddings', 'torch_dtype', 'checkpoint_format',
            'checkpoint_formats', 'checkpoint_format_ids', 'available_precisions', 'available_precision_ids'
        ]

    def create(self, validated_data):
        # Extract the many-to-many and foreign key data
        family = validated_data.pop('family_id')
        checkpoint_formats = validated_data.pop('checkpoint_format_ids', [])
        available_precisions = validated_data.pop('available_precision_ids', [])
        
        # Set the family foreign key
        validated_data['family'] = family
        
        # Create the LLMModel instance
        llm_model = LLMModel.objects.create(**validated_data)
        
        # Set the many-to-many relationships
        if checkpoint_formats:
            llm_model.checkpoint_formats.set(checkpoint_formats)
        if available_precisions:
            llm_model.available_precisions.set(available_precisions)
        
        return llm_model

    def update(self, instance, validated_data):
        # Extract the many-to-many and foreign key data
        family = validated_data.pop('family_id', None)
        checkpoint_formats = validated_data.pop('checkpoint_format_ids', None)
        available_precisions = validated_data.pop('available_precision_ids', None)
        
        # Update simple fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update foreign key if provided
        if family is not None:
            instance.family = family
        
        instance.save()
        
        # Update many-to-many relationships if provided
        if checkpoint_formats is not None:
            instance.checkpoint_formats.set(checkpoint_formats)
        if available_precisions is not None:
            instance.available_precisions.set(available_precisions)
        
        return instance
        


# ----------------------------------------------------------------------------------------
# VIEWSETS
# ----------------------------------------------------------------------------------------

class InferenceEngineDatabaseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    A ViewSet for listing and retrieving InferenceEngine data.
    """
    queryset = InferenceEngine.objects.all()
    serializer_class = InferenceEngineDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

class GPUShapeDatabaseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    A ViewSet for listing and retrieving GPUShape data.
    """
    queryset = GPUShape.objects.all()
    serializer_class = GPUShapeDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

class LLMModelDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting LLMModel data.
    """
    queryset = LLMModel.objects.all()
    serializer_class = LLMModelDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='LLMModelDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

