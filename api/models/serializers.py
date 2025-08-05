# api/models/serializers.py
from rest_framework import serializers
from .models import (
    LLMModel, InferenceEngine, GPUShape, 
    Precision, CheckpointFormat, GPUArch, LLMFamily, 
    InterconnectType, DeploymentStrategy, DeploymentOption
)



class DeploymentOptionSerializer(serializers.ModelSerializer):
    """
    Serializer for DeploymentOption model.
    
    Handles conversion from the GPU selector's computed data to Django model instances.
    This is the Django/DRF standard way to handle data transformation and validation.
    """
    
    # Accept strategy as string (from GPU selector logic)
    strategy = serializers.CharField()
    
    class Meta:
        model = DeploymentOption
        fields = [
            'shape', 'strategy', 'tensor_parallel_size', 
            'pipeline_parallel_size', 'memory_utilization',
            'estimated_cost_per_hour', 'performance_tier',
            'reasoning', 'nodes_required', 'model'
        ]
        extra_kwargs = {
            'model': {'required': False},  # Optional LLM model association
        }
    
    def validate_strategy(self, value):
        """
        Convert strategy string to DeploymentStrategy instance.
        Creates the strategy if it doesn't exist.
        """
        try:
            return DeploymentStrategy.objects.get(code=value)
        except DeploymentStrategy.DoesNotExist:
            # Create the strategy if it doesn't exist
            return DeploymentStrategy.objects.create(
                code=value,
                description=f"Auto-generated strategy: {value}"
            )
    
    def validate_performance_tier(self, value):
        """Validate performance tier choices"""
        valid_choices = ['premium', 'high', 'good', 'basic']
        if value not in valid_choices:
            raise serializers.ValidationError(
                f"Invalid performance tier: {value}. Must be one of {valid_choices}"
            )
        return value
    
    def validate(self, data):
        """Cross-field validation"""
        # Ensure memory utilization is reasonable
        if data.get('memory_utilization', 0) > 1.0:
            raise serializers.ValidationError(
                "Memory utilization cannot exceed 100%"
            )
        
        # Ensure cost is positive
        if data.get('estimated_cost_per_hour', 0) <= 0:
            raise serializers.ValidationError(
                "Estimated cost per hour must be positive"
            )
        
        return data


class DeploymentOptionListSerializer(serializers.ListSerializer):
    """
    Custom list serializer for bulk operations if needed.
    """
    
    def create(self, validated_data):
        """Bulk create deployment options"""
        return DeploymentOption.objects.bulk_create([
            DeploymentOption(**item) for item in validated_data
        ])


# Set the custom list serializer as the default for bulk operations
DeploymentOptionSerializer.Meta.list_serializer_class = DeploymentOptionListSerializer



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

class InterconnectTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterconnectType
        fields = ['id', 'code', 'bandwidth_gbps']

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
    interconnect_type = InterconnectTypeSerializer(read_only=True)
    interconnect_type_id = serializers.PrimaryKeyRelatedField(
        queryset=InterconnectType.objects.all(),
        write_only=True,
        help_text="Select interconnect type"
    )
    total_gpu_memory_gb = serializers.ReadOnlyField()
    memory_per_dollar_hour = serializers.ReadOnlyField()
    performance_score = serializers.ReadOnlyField()

    class Meta:
        model = GPUShape
        fields = [
            'id', 'name', 'gpu_arch', 'gpu_arch_id', 'gpu_vram_gb', 'gpus_per_node',
            'cpu_memory_gb', 'interconnect_type', 'interconnect_type_id', 
            'rdma_bandwidth_gbps', 'estimated_cost_per_hour', 'has_nvlink', 
            'supports_mig', 'per_gpu_memory_bandwidth_gbps', 'per_gpu_compute_tflops_bf16', 
            'region', 'local_nvme_gb', 'total_gpu_memory_gb',
            'memory_per_dollar_hour', 'performance_score'
        ]

    def create(self, validated_data):
        # Extract the foreign key data
        gpu_arch = validated_data.pop('gpu_arch_id')
        interconnect_type = validated_data.pop('interconnect_type_id')
        
        # Set the foreign keys
        validated_data['gpu_arch'] = gpu_arch
        validated_data['interconnect_type'] = interconnect_type
        
        # Create the GPUShape instance
        gpu_shape = GPUShape.objects.create(**validated_data)
        
        return gpu_shape

    def update(self, instance, validated_data):
        # Extract the foreign key data
        gpu_arch = validated_data.pop('gpu_arch_id', None)
        interconnect_type = validated_data.pop('interconnect_type_id', None)
        
        # Update simple fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update foreign keys if provided
        if gpu_arch is not None:
            instance.gpu_arch = gpu_arch
        if interconnect_type is not None:
            instance.interconnect_type = interconnect_type
        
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
    precision = PrecisionSerializer(read_only=True)
    precision_id = serializers.PrimaryKeyRelatedField(
        queryset=Precision.objects.all(),
        write_only=True,
        help_text="Select precision"
    )

    class Meta:
        model = LLMModel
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
        
        # Create the LLMModel instance
        llm_model = LLMModel.objects.create(**validated_data)
        
        return llm_model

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

