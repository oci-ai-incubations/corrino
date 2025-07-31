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
    supported_family_ids = serializers.PrimaryKeyRelatedField(
        queryset=LLMFamily.objects.all(),
        many=True,
        write_only=True,
        help_text="Select supported LLM families",
        required=False
    )
    supported_precisions = PrecisionSerializer(many=True, read_only=True)
    supported_precision_ids = serializers.PrimaryKeyRelatedField(
        queryset=Precision.objects.all(),
        many=True,
        write_only=True,
        help_text="Select supported precisions",
        required=False
    )
    supported_chk_formats = CheckpointFormatSerializer(many=True, read_only=True)
    supported_chk_format_ids = serializers.PrimaryKeyRelatedField(
        queryset=CheckpointFormat.objects.all(),
        many=True,
        write_only=True,
        help_text="Select supported checkpoint formats",
        required=False
    )
    supported_gpu_arches = GPUArchSerializer(many=True, read_only=True)
    supported_gpu_arch_ids = serializers.PrimaryKeyRelatedField(
        queryset=GPUArch.objects.all(),
        many=True,
        write_only=True,
        help_text="Select supported GPU architectures",
        required=False
    )

    class Meta:
        model = InferenceEngine
        fields = [
            'id', 'name', 'version', 'supported_families', 'supported_family_ids',
            'supported_precisions', 'supported_precision_ids', 'supported_chk_formats', 
            'supported_chk_format_ids', 'supported_gpu_arches', 'supported_gpu_arch_ids',
            'tp_support', 'pp_support', 'multinode_tp_support', 'needs_nvlink_for_tp', 
            'needs_rdma_for_xnode', 'container_image', 'docs_url'
        ]

    def create(self, validated_data):
        # Extract the many-to-many data
        supported_families = validated_data.pop('supported_family_ids', [])
        supported_precisions = validated_data.pop('supported_precision_ids', [])
        supported_chk_formats = validated_data.pop('supported_chk_format_ids', [])
        supported_gpu_arches = validated_data.pop('supported_gpu_arch_ids', [])
        
        # Create the InferenceEngine instance
        inference_engine = InferenceEngine.objects.create(**validated_data)
        
        # Set the many-to-many relationships
        if supported_families:
            inference_engine.supported_families.set(supported_families)
        if supported_precisions:
            inference_engine.supported_precisions.set(supported_precisions)
        if supported_chk_formats:
            inference_engine.supported_chk_formats.set(supported_chk_formats)
        if supported_gpu_arches:
            inference_engine.supported_gpu_arches.set(supported_gpu_arches)
        
        return inference_engine

    def update(self, instance, validated_data):
        # Extract the many-to-many data
        supported_families = validated_data.pop('supported_family_ids', None)
        supported_precisions = validated_data.pop('supported_precision_ids', None)
        supported_chk_formats = validated_data.pop('supported_chk_format_ids', None)
        supported_gpu_arches = validated_data.pop('supported_gpu_arch_ids', None)
        
        # Update simple fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        
        # Update many-to-many relationships if provided
        if supported_families is not None:
            instance.supported_families.set(supported_families)
        if supported_precisions is not None:
            instance.supported_precisions.set(supported_precisions)
        if supported_chk_formats is not None:
            instance.supported_chk_formats.set(supported_chk_formats)
        if supported_gpu_arches is not None:
            instance.supported_gpu_arches.set(supported_gpu_arches)
        
        return instance

class GPUShapeDatabaseSerializer(serializers.ModelSerializer):
    """
    Serializer for GPUShape
    """
    gpu_arch = GPUArchSerializer(read_only=True)
    gpu_arch_id = serializers.PrimaryKeyRelatedField(
        queryset=GPUArch.objects.all(),
        write_only=True,
        help_text="Select GPU architecture"
    )

    class Meta:
        model = GPUShape
        fields = [
            'id', 'name', 'gpu_arch', 'gpu_arch_id', 'vram_gb', 'gpus_per_node',
            'nvlink', 'rdma', 'region', 'local_nvme_gb'
        ]

    def create(self, validated_data):
        # Extract the foreign key data
        gpu_arch = validated_data.pop('gpu_arch_id')
        
        # Set the foreign key
        validated_data['gpu_arch'] = gpu_arch
        
        # Create the GPUShape instance
        gpu_shape = GPUShape.objects.create(**validated_data)
        
        return gpu_shape

    def update(self, instance, validated_data):
        # Extract the foreign key data
        gpu_arch = validated_data.pop('gpu_arch_id', None)
        
        # Update simple fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update foreign key if provided
        if gpu_arch is not None:
            instance.gpu_arch = gpu_arch
        
        instance.save()
        
        return instance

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

class InferenceEngineDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting InferenceEngine data.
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

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

class GPUShapeDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting GPUShape data.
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

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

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

