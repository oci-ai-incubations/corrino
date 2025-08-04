import json
import logging

from rest_framework import serializers

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.compute import ComputeInterface
from api.control_plane.model_garden import ModelGarden, LLMMemoryCalculator, LLMGPUSelector
from api.models.models import LLMModel, InferenceEngine, GPUShape
from api.models.lookups import Precision, CheckpointFormat, GPUArch, LLMFamily, InterconnectType, DeploymentStrategy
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
            'id', 'name', 'gpu_arch', 'gpu_arch_id', 'vram_gb', 'gpus_per_node',
            'system_memory_gb', 'interconnect_type', 'interconnect_type_id', 
            'rdma_bandwidth_gbps', 'estimated_cost_per_hour', 'has_nvlink', 
            'supports_mig', 'availability_tier', 'memory_bandwidth_gbps', 
            'compute_tflops', 'region', 'local_nvme_gb', 'total_gpu_memory_gb',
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

class ComputeModelSizeSerializer(serializers.Serializer):
    """
    Serializer for compute model size request
    """
    model_id = serializers.IntegerField(help_text="ID of the LLM model")
    sequence_length = serializers.IntegerField(help_text="Number of tokens in a sequence at inference time")
    batch_size = serializers.IntegerField(help_text="Number of tokens in a batch at inference time")

    def validate_model_id(self, value):
        try:
            LLMModel.objects.get(id=value)
        except LLMModel.DoesNotExist:
            raise serializers.ValidationError(f"LLM model with ID {value} does not exist.")
        return value

    def validate_sequence_length(self, value):
        if value <= 0:
            raise serializers.ValidationError("Sequence length must be positive.")
        return value

    def validate_batch_size(self, value):
        if value <= 0:
            raise serializers.ValidationError("Batch size must be positive.")
        return value


class GPUSelectionSerializer(serializers.Serializer):
    """
    Serializer for GPU selection request
    """
    model_id = serializers.IntegerField(help_text="ID of the LLM model")
    gpu_shape_id = serializers.IntegerField(required=False, help_text="Optional: ID of specific GPU shape to filter by")
    sequence_length = serializers.IntegerField(default=2048, help_text="Number of tokens in a sequence at inference time")
    batch_size = serializers.IntegerField(default=8, help_text="Number of tokens in a batch at inference time")
    cost_priority = serializers.ChoiceField(
        choices=['cost', 'performance', 'balanced'], 
        default='balanced',
        help_text="Optimization priority for GPU selection"
    )
    max_nodes = serializers.IntegerField(default=4, help_text="Maximum number of nodes to consider")
    availability_requirements = serializers.ChoiceField(
        choices=['high', 'medium', 'low'],
        default='medium',
        help_text="Minimum availability tier required"
    )

    def validate_model_id(self, value):
        try:
            LLMModel.objects.get(id=value)
        except LLMModel.DoesNotExist:
            raise serializers.ValidationError(f"LLM model with ID {value} does not exist.")
        return value

    def validate_gpu_shape_id(self, value):
        if value is not None:
            try:
                GPUShape.objects.get(id=value)
            except GPUShape.DoesNotExist:
                raise serializers.ValidationError(f"GPU shape with ID {value} does not exist.")
        return value

    def validate_sequence_length(self, value):
        if value <= 0:
            raise serializers.ValidationError("Sequence length must be positive.")
        return value

    def validate_batch_size(self, value):
        if value <= 0:
            raise serializers.ValidationError("Batch size must be positive.")
        return value

    def validate_max_nodes(self, value):
        if value <= 0 or value > 10:
            raise serializers.ValidationError("Max nodes must be between 1 and 10.")
        return value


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

    @action(detail=False, methods=['post'], url_path='compute-size')
    def compute_model_size(self, request):
        """
        Compute the memory requirements for a LLM model given sequence length and batch size.
        """
        serializer = ComputeModelSizeSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                model_id = serializer.validated_data['model_id']
                sequence_length = serializer.validated_data['sequence_length']
                batch_size = serializer.validated_data['batch_size']
                
                # Get the model
                model = LLMModel.objects.get(id=model_id)
                
                # Compute model size
                model_size_gb = ModelGarden.compute_model_size(model, sequence_length, batch_size)
                
                return Response({
                    'model_id': model_id,
                    'model_name': model.name,
                    'sequence_length': sequence_length,
                    'batch_size': batch_size,
                    'model_size_gb': round(model_size_gb, 2)
                }, status=status.HTTP_200_OK)
                
            except LLMModel.DoesNotExist:
                return Response({
                    'error': f'LLM model with ID {model_id} does not exist.'
                }, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                logger.error(f"Error computing model size: {e}")
                return Response({
                    'error': f'Error computing model size: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='gpu-selection')
    def gpu_selection(self, request):
        """
        Get optimal GPU deployment configurations for a LLM model.
        Returns ranked list of viable deployment options with performance tiers, costs, and reasoning.
        """
        serializer = GPUSelectionSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                model_id = serializer.validated_data['model_id']
                gpu_shape_id = serializer.validated_data.get('gpu_shape_id')
                sequence_length = serializer.validated_data['sequence_length']
                batch_size = serializer.validated_data['batch_size']
                cost_priority = serializer.validated_data['cost_priority']
                max_nodes = serializer.validated_data['max_nodes']
                availability_requirements = serializer.validated_data['availability_requirements']
                
                # Get the model
                model = LLMModel.objects.get(id=model_id)
                
                # Calculate memory requirements using the enhanced memory calculator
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
                
                # Filter GPU shapes if specific shape requested
                gpu_shapes = None
                exclude_shapes = []
                
                if gpu_shape_id:
                    try:
                        specific_shape = GPUShape.objects.get(id=gpu_shape_id)
                        gpu_shapes = [specific_shape]
                    except GPUShape.DoesNotExist:
                        return Response({
                            'error': f'GPU shape with ID {gpu_shape_id} does not exist.'
                        }, status=status.HTTP_404_NOT_FOUND)
                
                # Select GPU configurations
                selector = LLMGPUSelector(shapes=gpu_shapes)
                options = selector.select_gpu_configurations(
                    total_memory_gb=memory_breakdown["total"],
                    cost_priority=cost_priority,
                    max_nodes=max_nodes,
                    exclude_shapes=exclude_shapes,
                    availability_requirements=availability_requirements
                )
                
                # Format response data
                deployment_options = []
                for option_data, score in options:
                    deployment_options.append({
                        'gpu_shape': {
                            'id': option_data.shape.id,
                            'name': option_data.shape.name,
                            'vram_gb': option_data.shape.vram_gb,
                            'gpus_per_node': option_data.shape.gpus_per_node,
                            'total_gpu_memory_gb': option_data.shape.total_gpu_memory_gb,
                            'memory_bandwidth_gbps': option_data.shape.memory_bandwidth_gbps,
                            'compute_tflops': option_data.shape.compute_tflops,
                            'interconnect_type': option_data.shape.interconnect_type.code,
                            'has_nvlink': option_data.shape.has_nvlink,
                            'supports_mig': option_data.shape.supports_mig,
                            'availability_tier': option_data.shape.availability_tier,
                            'performance_score': option_data.shape.performance_score,
                            'estimated_cost_per_hour': option_data.shape.estimated_cost_per_hour,
                            'memory_per_dollar_hour': option_data.shape.memory_per_dollar_hour
                        },
                        'deployment_config': {
                            'strategy': option_data.strategy,
                            'tensor_parallel_size': option_data.tensor_parallel_size,
                            'pipeline_parallel_size': option_data.pipeline_parallel_size,
                            'nodes_required': option_data.nodes_required,
                            'memory_utilization': round(option_data.memory_utilization, 3),
                            'estimated_cost_per_hour': round(option_data.estimated_cost_per_hour, 2),
                            'performance_tier': option_data.performance_tier,
                            'reasoning': option_data.reasoning
                        },
                        'selection_score': round(score, 3)
                    })
                
                return Response({
                    'model': {
                        'id': model.id,
                        'name': model.name,
                        'num_param_in_billions': model.num_param_in_billions,
                        'family': model.family.name,
                        'precision': model.precision.code
                    },
                    'workload_config': {
                        'sequence_length': sequence_length,
                        'batch_size': batch_size,
                        'cost_priority': cost_priority,
                        'max_nodes': max_nodes,
                        'availability_requirements': availability_requirements
                    },
                    'memory_requirements': {
                        key: round(value, 2) for key, value in memory_breakdown.items()
                    },
                    'deployment_options': deployment_options,
                    'total_options_found': len(deployment_options)
                }, status=status.HTTP_200_OK)
                
            except LLMModel.DoesNotExist:
                return Response({
                    'error': f'LLM model with ID {model_id} does not exist.'
                }, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                logger.error(f"Error in GPU selection: {e}")
                return Response({
                    'error': f'Error in GPU selection: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

